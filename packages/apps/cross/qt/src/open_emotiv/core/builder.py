"""Visual experiment-builder operations over immutable specs.

Emotiv Studio's builder lets researchers assemble protocols without writing
code. Since `ExperimentSpec` is frozen, every edit here is a pure function
returning a new spec — the GUI holds one working copy and each operation is
individually validatable, so a broken intermediate state can never be saved
or run silently.
"""

from __future__ import annotations

import re
from dataclasses import replace

from open_emotiv.core.experiment import VALID_TASKS, ExperimentPhase, ExperimentSpec

PHASE_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


def normalize_key(text: str) -> str:
    """Coerce free text into a valid phase key (lowercase snake)."""
    key = re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")
    return key or "phase"


def unique_key(spec: ExperimentSpec, base: str) -> str:
    """A phase key that does not collide with existing phases."""
    base = normalize_key(base)
    existing = {phase.key for phase in spec.phases}
    if base not in existing:
        return base
    suffix = 2
    while f"{base}_{suffix}" in existing:
        suffix += 1
    return f"{base}_{suffix}"


def new_phase(spec: ExperimentSpec, title: str = "New phase") -> ExperimentPhase:
    """A sensible default phase whose key cannot collide."""
    return ExperimentPhase(
        key=unique_key(spec, title),
        title=title,
        instruction="",
        duration=60.0,
    )


def add_phase(
    spec: ExperimentSpec, phase: ExperimentPhase | None = None, index: int | None = None
) -> ExperimentSpec:
    """Insert a phase (default appended) into a copy of the spec."""
    phase = phase or new_phase(spec)
    phases = list(spec.phases)
    if index is None or index >= len(phases):
        phases.append(phase)
    else:
        phases.insert(max(0, index), phase)
    return replace(spec, phases=tuple(phases))


def remove_phase(spec: ExperimentSpec, key: str) -> ExperimentSpec:
    """Drop a phase by key; a no-op when the key is absent."""
    return replace(spec, phases=tuple(phase for phase in spec.phases if phase.key != key))


def move_phase(spec: ExperimentSpec, key: str, direction: int) -> ExperimentSpec:
    """Move a phase up (-1) or down (+1) one position."""
    phases = list(spec.phases)
    index = next((i for i, phase in enumerate(phases) if phase.key == key), None)
    if index is None:
        return spec
    target = index + (1 if direction > 0 else -1)
    if not 0 <= target < len(phases):
        return spec
    phases[index], phases[target] = phases[target], phases[index]
    return replace(spec, phases=tuple(phases))


def update_phase(spec: ExperimentSpec, phase_key: str, **fields) -> ExperimentSpec:
    """Replace fields on one phase, keeping keys unique when renamed.

    Unknown fields raise immediately — silent ignores in a builder GUI are
    how protocols end up meaning something other than what the author sees.
    """
    allowed = set(ExperimentPhase.__dataclass_fields__)
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"unknown phase fields: {sorted(unknown)}")
    phases = []
    edited_index = None
    for index, phase in enumerate(spec.phases):
        if phase.key != phase_key:
            phases.append(phase)
            continue
        edited_index = index
        phases.append(replace(phase, **fields))
    candidate = replace(spec, phases=tuple(phases))
    # Renaming a key onto an existing one corrupts phase lookup — rekey the
    # edited phase (and only that phase) instead.
    keys = [phase.key for phase in candidate.phases]
    if len(keys) != len(set(keys)) and edited_index is not None:
        fixed = list(candidate.phases)
        edited = fixed[edited_index]
        others = {phase.key for i, phase in enumerate(fixed) if i != edited_index}
        base = edited.key
        rekeyed = base
        suffix = 2
        while rekeyed in others:
            rekeyed = f"{base}_{suffix}"
            suffix += 1
        fixed[edited_index] = replace(edited, key=rekeyed)
        candidate = replace(candidate, phases=tuple(fixed))
    return candidate


def update_spec(spec: ExperimentSpec, **fields) -> ExperimentSpec:
    """Replace top-level spec fields with the same strictness as phases."""
    allowed = set(ExperimentSpec.__dataclass_fields__) - {"phases"}
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"unknown spec fields: {sorted(unknown)}")
    return replace(spec, **fields)


def phase_rows(spec: ExperimentSpec) -> list[dict]:
    """Flat display rows for the builder GUI."""
    rows = []
    for index, phase in enumerate(spec.phases):
        stimulus_count = 0
        if isinstance(phase.stimuli, dict):
            stimulus_count = len(phase.stimuli.get("items", []))
        elif isinstance(phase.stimuli, list):
            stimulus_count = len(phase.stimuli)
        elif isinstance(phase.stimuli, str) and phase.stimuli:
            stimulus_count = -1  # file-backed; resolved at load time
        rows.append(
            {
                "index": index,
                "key": phase.key,
                "title": phase.title,
                "instruction": phase.instruction,
                "duration": phase.duration,
                "condition": phase.condition,
                "feedback": phase.feedback,
                "task": phase.task,
                "sham": phase.sham,
                "stimuli": stimulus_count,
                "first": index == 0,
                "last": index == len(spec.phases) - 1,
            }
        )
    return rows


def builder_hints(spec: ExperimentSpec) -> list[str]:
    """Non-fatal authoring guidance beyond hard validation errors.

    Validation says what is broken; hints say what is unwise — the builder
    shows both so researchers catch design flaws before data collection.
    """
    hints = []
    if spec.phases and not any(phase.key.startswith("baseline") for phase in spec.phases):
        hints.append("No baseline phase — feedback normalization and effect sizes need one.")
    has_feedback = any(phase.feedback for phase in spec.phases)
    has_transfer = any(not phase.feedback and phase.duration >= 20 for phase in spec.phases[1:])
    if has_feedback and not has_transfer:
        hints.append(
            "Feedback phases without a no-feedback transfer phase — transfer is the efficacy test."
        )
    total = spec.total_duration
    if total > 3600:
        hints.append(
            f"Protocol runs {total / 60:.0f} min — fatigue degrades EEG quality past ~45 min."
        )
    for phase in spec.phases:
        if phase.feedback and phase.duration < 30:
            hints.append(
                f"{phase.key}: feedback block of {phase.duration:.0f}s is too short "
                "for adaptation (>= 30s)."
            )
        if phase.sham and phase.task == "none" and not phase.stimuli:
            hints.append(
                f"{phase.key}: sham phase with no task or stimuli — "
                "participants may notice nothing happening."
            )
        if phase.task in VALID_TASKS[:3] and phase.duration < 60:
            hints.append(f"{phase.key}: {phase.task} needs >= 60s for enough trials to analyze.")
    return hints
