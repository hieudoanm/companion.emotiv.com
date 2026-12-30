"""Configurable timed neurofeedback experiment protocols.

Experiments are versioned JSON documents so researchers can design,
share, and archive protocols instead of editing source code.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

VALID_TASKS = ("cpt", "nback", "oddball", "none")


@dataclass(frozen=True)
class ExperimentPhase:
    key: str
    title: str
    instruction: str
    duration: float
    condition: str = "low"
    feedback: bool = False
    task: str = "none"
    sham: bool = False
    stimuli: object = None  # inline stimulus list/dict or path to a stimulus-set JSON

    def validate(self) -> list[str]:
        errors = []
        if self.duration <= 0:
            errors.append(f"{self.key}: duration must be positive")
        if self.condition not in {"low", "high"}:
            errors.append(f"{self.key}: unknown condition {self.condition!r}")
        if self.task not in VALID_TASKS:
            errors.append(f"{self.key}: unknown task {self.task!r}")
        if self.sham and not self.feedback:
            errors.append(f"{self.key}: sham requires feedback to be enabled")
        return errors


@dataclass(frozen=True)
class ExperimentSpec:
    name: str
    phases: tuple[ExperimentPhase, ...]
    version: int = 1
    feedback_target: str = "attention"
    description: str = ""
    randomize_feedback_order: bool = False
    metadata: dict = field(default_factory=dict)

    @property
    def total_duration(self) -> float:
        return sum(phase.duration for phase in self.phases)

    def validate(self) -> list[str]:
        errors = []
        if not self.phases:
            errors.append("experiment has no phases")
        keys = [phase.key for phase in self.phases]
        if len(keys) != len(set(keys)):
            errors.append("phase keys must be unique")
        if self.feedback_target not in {"attention", "engagement", "alpha_relaxation", "flow"}:
            errors.append(f"unknown feedback target {self.feedback_target!r}")
        for phase in self.phases:
            errors.extend(phase.validate())
            if phase.stimuli:
                from open_emotiv.core.stimuli import load_stimulus_source

                try:
                    sequence = load_stimulus_source(phase.stimuli)
                    if sequence is not None:
                        errors.extend(f"{phase.key}: {error}" for error in sequence.validate())
                except (ValueError, OSError) as exc:
                    errors.append(f"{phase.key}: invalid stimulus set — {exc}")
        return errors

    def phase_at(self, elapsed: float) -> tuple[int, ExperimentPhase, float, float]:
        elapsed = max(0.0, elapsed)
        cursor = 0.0
        for index, phase in enumerate(self.phases):
            phase_elapsed = elapsed - cursor
            if phase_elapsed < phase.duration:
                return index, phase, phase_elapsed, phase_elapsed / phase.duration
            cursor += phase.duration
        final = self.phases[-1]
        return len(self.phases) - 1, final, final.duration, 1.0

    def phase_model(self, elapsed: float) -> list[dict[str, object]]:
        active, _phase, _phase_elapsed, progress = self.phase_at(elapsed)
        rows = []
        for index, phase in enumerate(self.phases):
            status = "complete" if index < active else "active" if index == active else "upcoming"
            rows.append(
                {
                    "n": f"{index + 1:02d}",
                    "title": phase.title,
                    "detail": phase.instruction,
                    "status": status,
                    "progress": progress if index == active else 1.0 if index < active else 0.0,
                    "feedback": phase.feedback,
                    "task": phase.task,
                }
            )
        return rows

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "name": self.name,
            "description": self.description,
            "feedback_target": self.feedback_target,
            "randomize_feedback_order": self.randomize_feedback_order,
            "metadata": self.metadata,
            "phases": [asdict(phase) for phase in self.phases],
        }

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n")
        return path

    @classmethod
    def from_dict(cls, payload: dict) -> ExperimentSpec:
        phases = tuple(ExperimentPhase(**row) for row in payload.get("phases", []))
        spec = cls(
            name=payload.get("name", "Untitled experiment"),
            phases=phases,
            version=int(payload.get("version", 1)),
            feedback_target=payload.get("feedback_target", "attention"),
            description=payload.get("description", ""),
            randomize_feedback_order=bool(payload.get("randomize_feedback_order", False)),
            metadata=dict(payload.get("metadata", {})),
        )
        errors = spec.validate()
        if errors:
            raise ValueError("Invalid experiment: " + "; ".join(errors))
        return spec

    @classmethod
    def load(cls, path: str | Path) -> ExperimentSpec:
        return cls.from_dict(json.loads(Path(path).read_text()))


def default_spec() -> ExperimentSpec:
    return ExperimentSpec(
        name="Attention regulation baseline",
        description="Baseline, two contingent feedback blocks, rest, and no-feedback transfer.",
        feedback_target="attention",
        phases=(
            ExperimentPhase(
                "baseline",
                "Baseline",
                "Rest with eyes open. Look at the fixation marker and minimize movement.",
                120.0,
                "low",
                False,
            ),
            ExperimentPhase(
                "feedback_1",
                "Feedback I",
                "Perform the attention task while using the visual feedback.",
                60.0,
                "high",
                True,
                "cpt",
            ),
            ExperimentPhase(
                "rest",
                "Rest",
                "Brief rest. Relax without closing your eyes.",
                30.0,
                "low",
                False,
            ),
            ExperimentPhase(
                "feedback_2",
                "Feedback II",
                "Repeat the attention task and try to sustain the target state.",
                60.0,
                "high",
                True,
                "cpt",
            ),
            ExperimentPhase(
                "transfer",
                "Transfer",
                "Continue the task without using the feedback meters.",
                30.0,
                "high",
                False,
                "cpt",
            ),
        ),
    )


DEFAULT_SPEC = default_spec()
PROTOCOL = DEFAULT_SPEC.phases
TOTAL_DURATION = DEFAULT_SPEC.total_duration


def phase_at(elapsed: float) -> tuple[int, ExperimentPhase, float, float]:
    return DEFAULT_SPEC.phase_at(elapsed)


def phase_model(elapsed: float) -> list[dict[str, object]]:
    return DEFAULT_SPEC.phase_model(elapsed)
