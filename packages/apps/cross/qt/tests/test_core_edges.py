"""Edge-case coverage across core modules."""

import numpy as np

from emotive_eeg_desktop.core.experiment import ExperimentPhase, ExperimentSpec, default_spec
from emotive_eeg_desktop.core.feedback import FeedbackController, FeedbackTarget, metric_for_target
from emotive_eeg_desktop.core.metrics import band_power_matrix, compute_metrics
from emotive_eeg_desktop.core.stats import cohens_d, correlation, learning_slope
from emotive_eeg_desktop.core.study import StudyRegistry
from emotive_eeg_desktop.core.task import SustainedAttentionTask
from emotive_eeg_desktop.core.tasks import NBackTask, OddballTask

# -- feedback.py edges ---------------------------------------------------------


def test_feedback_without_baseline_uses_raw_scaling():
    ctl = FeedbackController()
    state = ctl.update(80.0)
    assert not ctl.baseline_ready
    assert 0.0 <= state.normalised <= 1.0


def test_feedback_reset_restores_initial_state():
    ctl = FeedbackController()
    ctl.push_baseline_sample(50.0)
    ctl.finish_baseline()
    ctl.update(90.0)
    ctl.reset()
    assert not ctl.baseline_ready
    assert ctl.state.reward == 0.0
    assert ctl._smoothed is None


def test_finish_baseline_requires_two_samples():
    ctl = FeedbackController()
    ctl.push_baseline_sample(50.0)
    assert ctl.finish_baseline() == {}
    assert not ctl.baseline_ready
    ctl.push_baseline_sample(52.0)
    assert ctl.finish_baseline() != {}


def test_sham_empty_trajectory_falls_through():
    ctl = FeedbackController()
    ctl.load_sham_trajectory([])
    # Empty deque: contingent path still executes.
    state = ctl.update(60.0)
    assert state is not None


def test_metric_for_target_variants():
    class Snap:
        attention = 42.0
        relaxation = 66.0
        flow = 55.0
        band_power = {"alpha": 0.2, "theta": 0.2, "beta": 0.3}

    assert metric_for_target(Snap(), FeedbackTarget.ATTENTION) == 42.0
    assert metric_for_target(Snap(), FeedbackTarget.ALPHA_RELAXATION) == 66.0
    assert metric_for_target(Snap(), FeedbackTarget.FLOW) == 55.0
    assert metric_for_target(Snap(), FeedbackTarget.ENGAGEMENT) > 0


# -- experiment.py edges -------------------------------------------------------


def test_phase_validate_unknown_condition_and_task():
    phase = ExperimentPhase("x", "X", "", 10.0, "weird", False, "unknown-task")
    errors = phase.validate()
    assert any("condition" in e for e in errors)
    assert any("task" in e for e in errors)


def test_spec_validate_duplicate_keys_and_empty():
    spec = ExperimentSpec(
        name="dup",
        phases=(
            ExperimentPhase("a", "A", "", 10.0),
            ExperimentPhase("a", "A2", "", 10.0),
        ),
    )
    assert any("unique" in e for e in spec.validate())
    empty = ExperimentSpec(name="none", phases=())
    assert any("no phases" in e for e in empty.validate())


def test_phase_at_past_end_clamps_to_final():
    spec = default_spec()
    index, phase, elapsed, progress = spec.phase_at(99999.0)
    assert index == len(spec.phases) - 1
    assert progress == 1.0
    assert elapsed == phase.duration


def test_from_dict_defaults():
    spec = ExperimentSpec.from_dict(
        {"phases": [{"key": "a", "title": "A", "instruction": "", "duration": 10.0}]}
    )
    assert spec.name == "Untitled experiment"
    assert spec.version == 1
    assert spec.feedback_target == "attention"


# -- metrics.py edges ----------------------------------------------------------


def test_band_power_matrix_degenerate_input():
    result = band_power_matrix(np.zeros((14, 4)), 128)  # too few samples
    assert all(np.allclose(v, 0) for v in result.values())
    one_dim = band_power_matrix(np.zeros(10), 128)
    assert isinstance(one_dim, dict)


def test_compute_metrics_constant_signal():
    window = np.zeros((14, 512), dtype=np.float32)
    snapshot = compute_metrics(window, 128)
    assert 0.0 <= snapshot.attention <= 100.0
    assert set(snapshot.band_power) == {"delta", "theta", "alpha", "beta", "gamma"}
    assert len(snapshot.channel_power) == 14


# -- stats.py edges ------------------------------------------------------------


def test_cohens_d_single_value_groups():
    assert cohens_d([1.0], [2.0]) == 0.0


def test_correlation_length_mismatch():
    assert correlation([1, 2, 3], [1, 2]) == 0.0


def test_learning_slope_missing_phase():
    sessions = [{"phases": {}}, {"phases": {"other": {"attention": {"mean": 1.0}}}}]
    assert learning_slope(sessions) == 0.0


# -- study.py edges ------------------------------------------------------------


def test_registry_tolerates_corrupt_json(tmp_path):
    (tmp_path / "participants.json").write_text("{corrupt json!!")
    registry = StudyRegistry(tmp_path)
    assert registry.list_participants() == []


def test_record_session_creates_unknown_participant(tmp_path):
    registry = StudyRegistry(tmp_path)
    registry.record_session("P-new-auto", "file.json")
    assert registry.get("P-new-auto") is not None
    assert registry.session_files("P-new-auto") == ["file.json"]


def test_session_files_unknown_participant(tmp_path):
    registry = StudyRegistry(tmp_path)
    assert registry.session_files("P-ghost") == []


# -- task.py / tasks.py edges ----------------------------------------------------


def test_cpt_inactive_response_and_reset():
    task = SustainedAttentionTask()
    result = task.respond()
    assert result["outcome"] == "inactive"
    task.advance(0.1, True)
    task.respond()
    task.reset()
    assert task.hits == 0
    assert task.index == -1


def test_cpt_duplicate_response():
    task = SustainedAttentionTask()
    task.advance(0.1, True)
    # advance to a target stimulus
    while not task.sequence[task.index][1]:
        task.time += task.interval
        task.advance(0.0, True)
    first = task.respond()
    assert first["outcome"] == "hit"
    second = task.respond()
    assert second["outcome"] == "duplicate"


def test_cpt_false_alarm_on_distractor():
    task = SustainedAttentionTask()
    task.advance(0.1, True)
    while task.sequence[task.index][1]:
        task.time += task.interval
        task.advance(0.0, True)
    result = task.respond()
    assert result["outcome"] == "false_alarm"


def test_cpt_sequence_end_clamps():
    task = SustainedAttentionTask(count=8)
    for _ in range(200):
        task.advance(0.5, True)
    assert task.index == len(task.sequence) - 1


def test_nback_inactive_and_summary_empty():
    task = NBackTask()
    assert task.respond()["outcome"] == "inactive"
    summary = task.summary()
    assert summary["hit_rate"] == 0.0
    assert summary["stimuli_presented"] == 0


def test_nback_reset():
    task = NBackTask()
    task.advance(0.1, True)
    task.reset()
    assert task.index == -1
    assert task.symbol == ""


def test_oddball_inactive_and_false_alarm():
    task = OddballTask()
    assert task.respond()["outcome"] == "inactive"
    task.advance(0.1, True)
    while task.sequence[task.index]:
        task.time += task.interval
        task.advance(0.0, True)
    result = task.respond()
    assert result["outcome"] == "false_alarm"


def test_oddball_reset_and_summary():
    task = OddballTask()
    task.advance(0.1, True)
    task.reset()
    assert task.index == -1
    summary = task.summary()
    assert 0.0 < summary["deviant_rate"] < 0.5
