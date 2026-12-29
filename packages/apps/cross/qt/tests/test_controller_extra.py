"""Controller edge-path coverage."""

import json
from pathlib import Path

from emotive_eeg_desktop.app import BrainImageProvider
from emotive_eeg_desktop.controllers.session import SessionController
from emotive_eeg_desktop.core.experiment import ExperimentPhase, ExperimentSpec


def make_controller(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(
        "emotive_eeg_desktop.controllers.session.render_brain_png", lambda *_a, **_k: b""
    )
    return SessionController(BrainImageProvider())


def test_stop_when_not_running_is_noop(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.stop()  # no crash, no state change
    assert not ctl.running


def test_start_blocked_after_completion(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = ExperimentSpec(
        name="tiny",
        phases=(ExperimentPhase("baseline", "Baseline", "", 1.0),),
    )
    ctl.startExperiment()
    for _ in range(12):
        ctl._tick()
    assert ctl.completed
    ctl.startExperiment()  # ignored — must not restart
    assert not ctl.running


def test_use_replay_blocked_while_running(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    ctl.useReplay()  # early return — no status change
    assert "Streaming" in ctl.status
    ctl.stop()


def test_load_experiment_blocked_while_running(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    spec = ExperimentSpec(
        name="other",
        phases=(ExperimentPhase("baseline", "B", "", 10.0),),
    )
    path = spec.save(tmp_path / "e.json")
    assert not ctl.loadExperiment(str(path))
    assert "Stop the session" in ctl.status
    ctl.stop()


def test_load_experiment_missing_file(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    assert not ctl.loadExperiment(str(tmp_path / "does-not-exist.json"))
    assert "failed" in ctl.status.lower()


def test_set_unknown_participant(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.setParticipant("P-nonexistent")
    assert ctl.participantId == ""
    assert "Unknown participant" in ctl.status


def test_save_current_experiment(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    path = ctl.saveCurrentExperiment()
    payload = json.loads(Path(path).read_text())
    assert payload["name"] == ctl.experimentName
    assert Path(path).exists()


def test_respond_target_inactive_paths(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.respondTarget()  # not running — ignored
    ctl.startExperiment()
    ctl.respondTarget()  # running but no task during baseline
    responses = [e for e in ctl._events if e.get("type") == "response"]
    assert not responses
    ctl.stop()


def test_anonymous_export_goes_to_root(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    ctl._tick()
    exported = Path(ctl.exportSession())
    assert exported.parent == tmp_path / "Documents" / "emotive-eeg"


def test_feedback_properties_while_paused(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    assert not ctl.feedbackVisible
    assert ctl.reward == 0.0
    assert not ctl.feedbackGated
    assert ctl.feedbackThreshold == 0.5
    assert ctl.artifactFlags == "clean"
    assert ctl.taskSummary == "" if ctl.task is None else ctl.taskSummary


def test_connect_cortex_blocked_while_running(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    ctl.connectCortex()
    assert "Stop the session" in ctl.status
    ctl.stop()


def test_review_insights_behavior_correlation(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    rows = []
    for i in range(30):
        rows.append(
            {
                "time": i * 0.5,
                "phase": "feedback_1",
                "attention": 50 + i,
                "flow": 60.0,
                "cognitive_load": 40.0,
                "relaxation": 50.0,
                "signal_quality": 90.0,
            }
        )
    events = [
        {
            "type": "response",
            "outcome": "hit",
            "reaction_ms": 600 - i * 10,
            "time": i * 0.5,
            "phase": "feedback_1",
        }
        for i in range(3, 9)
    ]
    ctl._metric_rows = rows
    ctl._events = events
    ctl._review = __import__(
        "emotive_eeg_desktop.core.review", fromlist=["compute_review"]
    ).compute_review(rows, events, {})
    insights = ctl.reviewInsights
    assert any("correlation" in text for text in insights)


def test_metric_rows_include_reward_and_artifact(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    ctl._tick()
    row = ctl._metric_rows[-1]
    assert "reward" in row
    assert "artifact" in row
    assert "power_alpha" in row
    ctl.stop()
