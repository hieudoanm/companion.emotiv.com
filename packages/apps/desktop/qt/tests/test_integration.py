"""End-to-end integration of feedback loop, sham, participants, experiments, exports."""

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
    monkeypatch.setattr(
        "emotive_eeg_desktop.controllers.session.render_review_png", lambda *_a, **_k: b""
    )
    monkeypatch.setattr(
        "emotive_eeg_desktop.controllers.session.StudyRegistry",
        lambda: __import__(
            "emotive_eeg_desktop.core.study", fromlist=["StudyRegistry"]
        ).StudyRegistry(tmp_path / "study"),
    )
    return SessionController(BrainImageProvider())


def test_feedback_controller_integrates_with_baseline(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    for _ in range(50):
        ctl._tick()
    assert len(ctl.feedback._baseline_samples) > 10
    ctl._stream_time = 119.9
    ctl._tick()
    ctl._tick()
    assert ctl.phaseTitle == "Feedback I"
    assert ctl.feedback.baseline_ready
    assert ctl.feedbackVisible
    assert 0.0 <= ctl.reward <= 1.0


def test_sham_replays_contingent_trajectory(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    spec = ExperimentSpec(
        name="sham test",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 20.0),
            ExperimentPhase("feedback_1", "Real", "", 15.0, "high", True, "cpt"),
            ExperimentPhase("sham_block", "Sham", "", 15.0, "high", True, "cpt", True),
        ),
    )
    ctl.spec = spec
    ctl.startExperiment()
    # Run through baseline.
    for _ in range(160):
        ctl._tick()
    ctl._stream_time = 20.0
    ctl._tick()
    assert ctl.phaseTitle == "Real"
    # Collect contingent rewards.
    for _ in range(80):
        ctl._tick()
    assert len(ctl._sham_memory) > 20
    # Move into sham phase.
    ctl._stream_time = 35.0
    ctl._tick()
    assert ctl.phaseTitle == "Sham"
    assert ctl.shamActive
    assert ctl.feedback.sham_active
    memory_prefix = list(ctl._sham_memory)
    sham_rewards = []
    for _ in range(10):
        ctl._tick()
        sham_rewards.append(ctl.reward)
    # Sham rewards must exactly replay the prerecorded contingent trajectory.
    assert sham_rewards == memory_prefix[:10]


def test_experiment_loading_switches_protocol(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    spec = ExperimentSpec(
        name="short nback study",
        feedback_target="engagement",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 30.0),
            ExperimentPhase("feedback_1", "Memory", "", 30.0, "high", True, "nback"),
        ),
    )
    path = spec.save(tmp_path / "exp.json")
    assert ctl.loadExperiment(str(path))
    assert ctl.experimentName == "short nback study"
    ctl.startExperiment()
    ctl._stream_time = 30.1
    ctl._tick()
    assert ctl.phaseTitle == "Memory"
    assert ctl.task is not None
    assert "back" in ctl.task.instruction


def test_load_rejects_invalid_experiment(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    bad = tmp_path / "bad.json"
    bad.write_text('{"name": "x", "phases": []}')
    assert not ctl.loadExperiment(str(bad))
    assert "failed" in ctl.status.lower()


def test_participant_lifecycle_and_session_recording(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.createParticipant("pilot1")
    assert ctl.participantId == "P-pilot1"
    ctl.startExperiment()
    for _ in range(20):
        ctl._tick()
    exported = Path(ctl.exportSession())
    assert exported.parent.name == "P-pilot1"
    assert "P-pilot1" in ctl.registry.session_files("P-pilot1")[0] or ctl.registry.session_files(
        "P-pilot1"
    )


def test_export_writes_all_formats(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    for _ in range(20):
        ctl._tick()
    stem = Path(ctl.exportSession()).with_suffix("")
    base = str(stem)
    assert Path(base + ".npz").exists()
    assert Path(base + "-metrics.csv").exists()
    assert Path(base + "-events.tsv").exists()
    assert Path(base + "-channels.tsv").exists()
    assert Path(base + ".edf").exists()
    payload = json.loads(Path(base + ".json").read_text())
    assert payload["statistics"]["phases"]
    assert payload["experiment"]["name"]
    assert payload["feedback"]["target"] == "attention"
    assert payload["export_formats"] == ["json", "npz", "csv", "tsv", "edf", "png"]


def test_review_built_on_completion(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    spec = ExperimentSpec(
        name="quick",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 5.0),
            ExperimentPhase("feedback_1", "Feedback", "", 5.0, "high", True, "cpt"),
        ),
    )
    ctl.spec = spec
    ctl.startExperiment()
    for _ in range(30):
        ctl._tick()
    ctl._stream_time = 5.0
    for _ in range(50):
        ctl._tick()
    assert ctl.completed
    assert ctl.reviewReady
    model = ctl.reviewModel
    assert {row["phase"] for row in model} == {"baseline", "feedback 1"}
    assert ctl.reviewInsights


def test_cortex_error_surfaces(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.connectCortex()
    assert ctl.cortexStatus == "error"
    assert "EMOTIV_CLIENT_ID" in ctl.cortexError
    assert ctl.sourceKind == "replay"


def test_task_is_fresh_per_phase(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.startExperiment()
    ctl._stream_time = 120.1
    ctl._tick()
    first_task = ctl.task
    ctl._stream_time = 210.1
    ctl._tick()
    assert ctl.phaseTitle == "Feedback II"
    assert ctl.task is not first_task
