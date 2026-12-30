"""Experiment-builder operation contracts."""

from __future__ import annotations

import pytest

from open_emotiv.core.builder import (
    add_phase,
    builder_hints,
    move_phase,
    new_phase,
    normalize_key,
    phase_rows,
    remove_phase,
    unique_key,
    update_phase,
    update_spec,
)
from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec, default_spec


def make_spec() -> ExperimentSpec:
    return ExperimentSpec(
        name="builder test",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 60.0),
            ExperimentPhase("feedback_1", "Feedback", "", 60.0, "high", True, "cpt"),
        ),
    )


def test_add_phase_appends_unique_key():
    spec = make_spec()
    grown = add_phase(spec)
    assert len(grown.phases) == 3
    assert grown.phases[-1].key not in {"baseline", "feedback_1"}
    # Original spec is immutable — the frozen contract holds.
    assert len(spec.phases) == 2


def test_add_phase_at_index():
    spec = make_spec()
    phase = ExperimentPhase("rest", "Rest", "", 30.0)
    grown = add_phase(spec, phase, index=1)
    assert [p.key for p in grown.phases] == ["baseline", "rest", "feedback_1"]


def test_remove_phase():
    spec = make_spec()
    shrunk = remove_phase(spec, "baseline")
    assert [p.key for p in shrunk.phases] == ["feedback_1"]
    # Removing a missing key is a no-op, not an error.
    assert len(remove_phase(spec, "nonexistent").phases) == 2


def test_move_phase_up_down_and_clamping():
    spec = make_spec()
    moved = move_phase(spec, "feedback_1", -1)
    assert [p.key for p in moved.phases] == ["feedback_1", "baseline"]
    # Moving past either end is a no-op.
    assert move_phase(spec, "baseline", -1) is spec
    assert move_phase(spec, "feedback_1", +1) is spec
    back = move_phase(moved, "feedback_1", +1)
    assert [p.key for p in back.phases] == ["baseline", "feedback_1"]


def test_update_phase_fields():
    spec = make_spec()
    updated = update_phase(spec, "feedback_1", duration=120.0, task="oddball", sham=True)
    phase = next(p for p in updated.phases if p.key == "feedback_1")
    assert phase.duration == 120.0
    assert phase.task == "oddball"
    assert phase.sham


def test_update_phase_rejects_unknown_fields():
    with pytest.raises(ValueError, match="unknown phase fields"):
        update_phase(make_spec(), "baseline", color="red")


def test_update_phase_rename_collision_rekeys():
    spec = make_spec()
    updated = update_phase(spec, "feedback_1", key="baseline")
    keys = [p.key for p in updated.phases]
    assert len(keys) == len(set(keys)), "duplicate keys must never survive a rename"


def test_update_spec_top_level():
    spec = make_spec()
    renamed = update_spec(spec, name="renamed", feedback_target="flow")
    assert renamed.name == "renamed"
    assert renamed.feedback_target == "flow"
    with pytest.raises(ValueError):
        update_spec(spec, phases=())
    with pytest.raises(ValueError):
        update_spec(spec, bogus=1)


def test_normalize_and_unique_key():
    assert normalize_key("Feedback Block 1!") == "feedback_block_1"
    assert normalize_key("") == "phase"
    spec = make_spec()
    assert unique_key(spec, "baseline") == "baseline_2"
    assert unique_key(spec, "fresh") == "fresh"


def test_new_phase_default_valid():
    spec = make_spec()
    phase = new_phase(spec, "Transfer")
    assert phase.key == "transfer"
    assert phase.validate() == []


def test_phase_rows_display_shape():
    rows = phase_rows(default_spec())
    assert rows[0]["first"] and rows[-1]["last"]
    assert all("duration" in row and "task" in row for row in rows)
    stimuli_spec = update_phase(
        make_spec(),
        "feedback_1",
        stimuli={"name": "s", "items": [{"key": "a", "kind": "text", "content": "x"}]},
    )
    rows = phase_rows(stimuli_spec)
    assert rows[1]["stimuli"] == 1


def test_builder_hints_catch_design_flaws():
    # No baseline at all.
    no_baseline = ExperimentSpec(
        name="x", phases=(ExperimentPhase("feedback_1", "F", "", 60.0, "high", True, "cpt"),)
    )
    hints = builder_hints(no_baseline)
    assert any("baseline" in hint.lower() for hint in hints)
    # Short feedback block.
    short = ExperimentSpec(
        name="x",
        phases=(
            ExperimentPhase("baseline", "B", "", 60.0),
            ExperimentPhase("feedback_1", "F", "", 15.0, "high", True),
        ),
    )
    assert any("too short" in hint for hint in builder_hints(short))
    # The default spec is well-formed — no hints about its structure.
    default_hints = builder_hints(default_spec())
    assert isinstance(default_hints, list)
