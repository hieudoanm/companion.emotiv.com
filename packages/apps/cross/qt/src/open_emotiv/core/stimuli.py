"""Time-locked media stimulus presentation — the Emotiv Studio workflow.

A stimulus set is a versioned, shareable JSON document listing media items
(text, images, blank gaps) with display durations and analysis labels. The
presenter advances with the acquisition clock and emits precisely timestamped
`stimulus_started`/`stimulus_ended` events into the same stream as task and
marker events, so every millisecond of media exposure is locked to the EEG
record for downstream response and ERP analysis.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path

STIMULUS_KINDS = ("text", "image", "blank")
PRESENTATION_MODES = ("fixed", "random", "counterbalanced")


@dataclass(frozen=True)
class Stimulus:
    key: str
    kind: str
    content: str = ""  # text body, or image file path/URL
    duration: float = 4.0
    label: str = ""  # analysis grouping label (defaults to key)
    variant: str = ""  # A/B comparison group tag

    def validate(self) -> list[str]:
        errors = []
        if self.kind not in STIMULUS_KINDS:
            errors.append(f"{self.key}: unknown stimulus kind {self.kind!r}")
        if self.duration <= 0:
            errors.append(f"{self.key}: duration must be positive")
        if self.kind in {"text", "image"} and not self.content:
            errors.append(f"{self.key}: {self.kind} stimulus requires content")
        return errors

    @property
    def analysis_label(self) -> str:
        return self.label or self.key


@dataclass(frozen=True)
class StimulusSequence:
    """An ordered media presentation plan with randomization support."""

    name: str
    items: tuple[Stimulus, ...]
    mode: str = "fixed"
    loop: bool = False
    gap_seconds: float = 0.0  # blank inter-stimulus interval
    version: int = 1

    def validate(self) -> list[str]:
        errors = []
        if not self.items:
            errors.append("stimulus sequence has no items")
        keys = [item.key for item in self.items]
        if len(keys) != len(set(keys)):
            errors.append("stimulus keys must be unique")
        if self.mode not in PRESENTATION_MODES:
            errors.append(f"unknown presentation mode {self.mode!r}")
        if self.gap_seconds < 0:
            errors.append("gap_seconds cannot be negative")
        for item in self.items:
            errors.extend(item.validate())
        return errors

    def order(self, participant_index: int = 0, seed: int | None = None) -> list[Stimulus]:
        """Resolve the presentation order for one participant.

        `fixed` preserves the authored order. `random` shuffles reproducibly
        per participant when seeded. `counterbalanced` rotates a Latin-square
        row by participant index so order effects distribute across a sample.
        """
        items = list(self.items)
        if self.mode == "random":
            rng = random.Random((seed or 0) * 100003 + participant_index)
            rng.shuffle(items)
        elif self.mode == "counterbalanced" and items:
            shift = participant_index % len(items)
            items = items[shift:] + items[:shift]
        return items

    def total_duration(self, participant_index: int = 0) -> float:
        ordered = self.order(participant_index)
        gaps = self.gap_seconds * max(0, len(ordered) - 1)
        return sum(item.duration for item in ordered) + gaps

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "name": self.name,
            "mode": self.mode,
            "loop": self.loop,
            "gap_seconds": self.gap_seconds,
            "items": [asdict(item) for item in self.items],
        }

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n")
        return path

    @classmethod
    def from_dict(cls, payload: dict) -> StimulusSequence:
        try:
            items = tuple(Stimulus(**row) for row in payload.get("items", []))
        except TypeError as exc:
            raise ValueError(f"Invalid stimulus item fields: {exc}") from exc
        sequence = cls(
            name=payload.get("name", "Untitled stimulus set"),
            items=items,
            mode=payload.get("mode", "fixed"),
            loop=bool(payload.get("loop", False)),
            gap_seconds=float(payload.get("gap_seconds", 0.0)),
            version=int(payload.get("version", 1)),
        )
        errors = sequence.validate()
        if errors:
            raise ValueError("Invalid stimulus sequence: " + "; ".join(errors))
        return sequence

    @classmethod
    def load(cls, path: str | Path) -> StimulusSequence:
        return cls.from_dict(json.loads(Path(path).read_text()))


class StimulusPresenter:
    """Runtime presentation state machine driven by the acquisition clock.

    Mirrors the cognitive-task architecture: the controller calls
    `advance(dt, active)` once per chunk and receives time-locked events.
    """

    def __init__(
        self, sequence: StimulusSequence, participant_index: int = 0, seed: int = 0
    ) -> None:
        self.sequence = sequence
        self.ordered = sequence.order(participant_index, seed)
        self.position = -1  # -1 = not started, len(ordered) = exhausted
        self.item_time = 0.0
        self.in_gap = False
        self.time = 0.0
        self.presented = 0

    @property
    def current(self) -> Stimulus | None:
        if 0 <= self.position < len(self.ordered) and not self.in_gap:
            return self.ordered[self.position]
        return None

    @property
    def exhausted(self) -> bool:
        return self.position >= len(self.ordered)

    def _start(self, index: int) -> dict:
        stimulus = self.ordered[index]
        self.presented += 1
        return {
            "type": "stimulus_started",
            "stimulus": stimulus.key,
            "kind": stimulus.kind,
            "label": stimulus.analysis_label,
            "value": stimulus.analysis_label,
            "variant": stimulus.variant,
            "content": stimulus.content if stimulus.kind == "text" else "",
            "index": index,
            "task_time": round(self.time, 3),
        }

    def advance(self, dt: float, active: bool) -> list[dict]:
        events: list[dict] = []
        if not active or self.exhausted:
            return events
        self.time += dt
        self.item_time += dt
        if self.position < 0:
            self.position = 0
            self.item_time = 0.0
            events.append(self._start(0))
            return events
        current = self.ordered[self.position] if self.position < len(self.ordered) else None
        if current is None:
            return events
        boundary = self.sequence.gap_seconds if self.in_gap else current.duration
        if self.item_time < boundary:
            return events
        # Boundary crossed: end the current stimulus or the gap.
        self.item_time = 0.0
        if not self.in_gap:
            events.append(
                {
                    "type": "stimulus_ended",
                    "stimulus": current.key,
                    "label": current.analysis_label,
                    "variant": current.variant,
                    "index": self.position,
                    "task_time": round(self.time, 3),
                }
            )
            if self.sequence.gap_seconds > 0:
                self.in_gap = True
                return events
        else:
            self.in_gap = False
        self.position += 1
        if self.position >= len(self.ordered):
            if self.sequence.loop:
                self.position = 0
            else:
                return events
        events.append(self._start(self.position))
        return events

    def reset(self) -> None:
        self.position = -1
        self.item_time = 0.0
        self.in_gap = False
        self.time = 0.0
        self.presented = 0

    def summary(self) -> dict:
        return {
            "sequence": self.sequence.name,
            "mode": self.sequence.mode,
            "items": len(self.ordered),
            "presented": self.presented,
            "exhausted": self.exhausted,
        }


def load_stimulus_source(source) -> StimulusSequence | None:
    """Resolve a phase-level stimulus reference.

    Accepts an inline item list, a mapping with `items`, or a path to a
    stimulus-set JSON document. Returns None when no stimuli are configured.
    """
    if source is None or source == "":
        return None
    if isinstance(source, StimulusSequence):
        return source
    if isinstance(source, list):
        return StimulusSequence.from_dict({"name": "inline stimuli", "items": source})
    if isinstance(source, dict):
        return StimulusSequence.from_dict(source)
    if isinstance(source, str):
        return StimulusSequence.load(source)
    raise ValueError(f"unsupported stimulus source: {type(source).__name__}")
