"""Configurable experiment designer tests."""

import pytest

from emotive_eeg_desktop.core.experiment import (
    ExperimentPhase,
    ExperimentSpec,
    default_spec,
)


def test_default_spec_roundtrip_json(tmp_path):
    spec = default_spec()
    path = spec.save(tmp_path / "experiment.json")
    loaded = ExperimentSpec.load(path)
    assert loaded.name == spec.name
    assert loaded.total_duration == 300.0
    assert len(loaded.phases) == 5
    assert loaded.phases[1].task == "cpt"
    assert loaded.to_dict() == spec.to_dict()


def test_custom_spec_validation():
    spec = ExperimentSpec(
        name="bad",
        phases=(ExperimentPhase("a", "A", "", 0.0),),
        feedback_target="unknown",
    )
    errors = spec.validate()
    assert any("duration" in e for e in errors)
    assert any("feedback target" in e for e in errors)


def test_load_rejects_invalid_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        '{"name": "x", "phases": [{"key": "a", "title": "A", "instruction": "", "duration": -5}]}'
    )
    with pytest.raises(ValueError, match="duration"):
        ExperimentSpec.load(path)


def test_sham_phase_configuration():
    spec = ExperimentSpec(
        name="sham study",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 60.0),
            ExperimentPhase("sham_block", "Feedback", "", 60.0, "high", True, "cpt", True),
        ),
    )
    assert spec.validate() == []
    assert spec.phases[1].sham


def test_sham_requires_feedback():
    phase = ExperimentPhase("x", "X", "", 10.0, "high", False, "cpt", True)
    assert any("sham requires feedback" in e for e in phase.validate())


def test_phase_model_includes_task_and_feedback():
    model = default_spec().phase_model(130.0)
    active = [row for row in model if row["status"] == "active"][0]
    assert active["title"] == "Feedback I"
    assert active["task"] == "cpt"
    assert active["feedback"] is True
