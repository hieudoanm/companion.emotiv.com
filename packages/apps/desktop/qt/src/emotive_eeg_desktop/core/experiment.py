"""Timed neurofeedback experiment protocol."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExperimentPhase:
    key: str
    title: str
    instruction: str
    duration: float
    condition: str
    feedback: bool


PROTOCOL: tuple[ExperimentPhase, ...] = (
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
    ),
    ExperimentPhase(
        "transfer",
        "Transfer",
        "Continue the task without using the feedback meters.",
        30.0,
        "high",
        False,
    ),
)

TOTAL_DURATION = sum(phase.duration for phase in PROTOCOL)


def phase_at(elapsed: float) -> tuple[int, ExperimentPhase, float, float]:
    """Return index, phase, phase elapsed time, and phase progress."""
    elapsed = max(0.0, elapsed)
    cursor = 0.0
    for index, phase in enumerate(PROTOCOL):
        phase_elapsed = elapsed - cursor
        if phase_elapsed < phase.duration:
            return index, phase, phase_elapsed, phase_elapsed / phase.duration
        cursor += phase.duration
    final = PROTOCOL[-1]
    return len(PROTOCOL) - 1, final, final.duration, 1.0


def phase_model(elapsed: float) -> list[dict[str, object]]:
    active, _phase, phase_elapsed, progress = phase_at(elapsed)
    rows = []
    for index, phase in enumerate(PROTOCOL):
        status = "complete" if index < active else "active" if index == active else "upcoming"
        rows.append(
            {
                "n": f"{index + 1:02d}",
                "title": phase.title,
                "detail": phase.instruction,
                "status": status,
                "progress": progress if index == active else 1.0 if index < active else 0.0,
            }
        )
    return rows
