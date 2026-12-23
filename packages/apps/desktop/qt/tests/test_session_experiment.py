"""Session experiment integration tests."""

import json
from pathlib import Path

import numpy as np

from emotive_eeg_desktop.app import BrainImageProvider
from emotive_eeg_desktop.controllers.session import SessionController


def test_experiment_transitions_and_baseline(qapp, monkeypatch):
    monkeypatch.setattr(
        "emotive_eeg_desktop.controllers.session.render_brain_png", lambda *_args, **_k: b""
    )
    ctl = SessionController(BrainImageProvider())
    ctl.startExperiment()
    for _ in range(48):
        ctl._tick()
    ctl._stream_time = 119.875
    ctl._tick()
    ctl._tick()
    ctl.respondTarget()
    assert ctl.phaseTitle == "Feedback I"
    assert ctl.baselineReady
    assert ctl._baseline["attention"] > 0
    assert len(ctl._events) >= 3
    assert ctl.source.condition == "high"
    assert ctl.taskActive
    assert ctl.taskSymbol
    assert any(event["type"] in {"stimulus_started", "response"} for event in ctl._events)

    ctl._stream_time = 269.875
    ctl._tick()
    assert ctl.phaseTitle == "Transfer"
    assert ctl.feedbackMasked


def test_export_contains_raw_data_events_and_metrics(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    ctl = SessionController(BrainImageProvider())
    ctl.startExperiment()
    for _ in range(20):
        ctl._tick()
    exported = Path(ctl.exportSession())
    payload = json.loads(exported.read_text())
    assert payload["source"]["device"] == "Emotiv EPOC"
    assert payload["events"][0]["phase"] == "baseline"
    assert "task" in payload
    assert len(payload["metrics"]) == 20
    arrays = exported.with_suffix(".npz")
    with np.load(arrays) as data:
        assert data["eeg"].shape == (320, 14)
        assert int(data["sampling_rate"]) == 128


def test_resume_does_not_duplicate_phase_events(qapp):
    ctl = SessionController(BrainImageProvider())
    ctl.startExperiment()
    ctl.stop()
    ctl.startExperiment()
    phase_events = [event for event in ctl._events if event["type"] == "phase_started"]
    assert len(phase_events) == 1
