"""Post-session annotation and segmentation labels.

EmotivPRO-style review workflow: after recording, the researcher scrubs the
session, drops time-anchored annotations (artefacts, observations, segment
boundaries), and uses them to re-segment or re-epoch the export. Annotations
live in a sidecar JSON next to the session export — portable, diffable, and
never locked inside the application.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

ANNOTATION_KINDS = ("note", "artifact", "segment_start", "segment_end", "marker")


@dataclass
class Annotation:
    time: float  # seconds relative to session start
    label: str
    kind: str = "note"
    duration: float = 0.0
    created: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if self.kind not in ANNOTATION_KINDS:
            raise ValueError(f"unknown annotation kind: {self.kind}")
        if self.duration < 0:
            raise ValueError("annotation duration cannot be negative")


class AnnotationStore:
    """Ordered annotation collection persisted as a session sidecar file."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._items: list[Annotation] = []
        if self.path is not None and self.path.exists():
            self.load(self.path)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self.items())

    def items(self) -> list[Annotation]:
        return sorted(self._items, key=lambda a: (a.time, a.created))

    def add(self, when: float, label: str, kind: str = "note", duration: float = 0.0) -> Annotation:
        if not label.strip():
            raise ValueError("annotation label cannot be empty")
        if when < 0:
            raise ValueError("annotation time cannot be negative")
        annotation = Annotation(round(float(when), 3), label.strip(), kind, float(duration))
        self._items.append(annotation)
        return annotation

    def remove(self, index: int) -> Annotation:
        ordered = self.items()
        if not 0 <= index < len(ordered):
            raise IndexError(f"annotation index {index} out of range")
        victim = ordered[index]
        self._items.remove(victim)
        return victim

    def edit(self, index: int, label: str | None = None, kind: str | None = None) -> Annotation:
        ordered = self.items()
        if not 0 <= index < len(ordered):
            raise IndexError(f"annotation index {index} out of range")
        target = ordered[index]
        if label is not None:
            if not label.strip():
                raise ValueError("annotation label cannot be empty")
            target.label = label.strip()
        if kind is not None:
            if kind not in ANNOTATION_KINDS:
                raise ValueError(f"unknown annotation kind: {kind}")
            target.kind = kind
        return target

    def in_range(self, start: float, end: float) -> list[Annotation]:
        return [a for a in self.items() if start <= a.time <= end]

    def to_events(self) -> list[dict]:
        """BIDS-like event rows so annotations join epoching and export flows."""
        return [
            {
                "time": a.time,
                "type": "annotation",
                "label": a.label,
                "value": a.label,
                "kind": a.kind,
                "duration": a.duration,
            }
            for a in self.items()
        ]

    def segments(self) -> list[dict]:
        """Pair `segment_start`/`segment_end` annotations into segment rows.

        An unclosed start runs to the next start or the recording end (the
        caller clamps); a bare end without a start is ignored.
        """
        segments: list[dict] = []
        open_start: Annotation | None = None
        for annotation in self.items():
            if annotation.kind == "segment_start":
                if open_start is not None:
                    segments.append(
                        {
                            "label": open_start.label,
                            "start": open_start.time,
                            "end": annotation.time,
                        }
                    )
                open_start = annotation
            elif annotation.kind == "segment_end" and open_start is not None:
                segments.append(
                    {"label": open_start.label, "start": open_start.time, "end": annotation.time}
                )
                open_start = None
        return segments

    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path) if path else self.path
        if target is None:
            raise ValueError("no annotation file path configured")
        payload = {"version": 1, "annotations": [asdict(a) for a in self.items()]}
        target.write_text(json.dumps(payload, indent=2) + "\n")
        return target

    def load(self, path: str | Path) -> None:
        payload = json.loads(Path(path).read_text())
        self._items = [Annotation(**row) for row in payload.get("annotations", [])]

    @classmethod
    def for_session(cls, session_json: str | Path) -> AnnotationStore:
        """Sidecar path convention: `<stem>.json` → `<stem>-annotations.json`."""
        session = Path(session_json)
        sidecar = session.with_name(f"{session.stem}-annotations.json")
        return cls(sidecar)
