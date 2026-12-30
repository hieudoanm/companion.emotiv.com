"""Batch pipeline and HTML report contracts."""

from __future__ import annotations

import json

import numpy as np
import pytest

from open_emotiv.core.annotations import AnnotationStore
from open_emotiv.core.pipeline import (
    load_session,
    process_directory,
    process_recording,
    scan_artifacts,
    spectral_summary,
)
from open_emotiv.core.report import main as report_main
from open_emotiv.core.report import render_html_report, write_report
from open_emotiv.core.stream import CHANNELS

SR = 128


def realistic_eeg(duration: int, seed: int = 5) -> np.ndarray:
    """EEG-like signal: dominant alpha/theta oscillations plus modest noise."""
    rng = np.random.default_rng(seed)
    n = duration * SR
    t = np.arange(n) / SR
    rows = []
    for channel in range(len(CHANNELS)):
        alpha = 8.0 * np.sin(2 * np.pi * 10.0 * t + channel * 0.3)
        theta = 5.0 * np.sin(2 * np.pi * 6.0 * t + channel * 0.2)
        beta = 1.5 * np.sin(2 * np.pi * 20.0 * t + channel)
        noise = rng.normal(0, 1.2, n)
        rows.append(alpha + theta + beta + noise)
    return np.asarray(rows, dtype=np.float32).T


def make_session(tmp_path, n_trials: int = 12, duration: int = 30) -> tuple:
    """Write a minimal but complete session export folder."""
    eeg = realistic_eeg(duration).copy()
    events = []
    for trial in range(n_trials):
        kind = "target" if trial % 3 == 0 else "standard"
        onset = 2.0 + trial * 2.0
        events.append(
            {"time": onset, "type": "stimulus_started", "value": kind, "target": kind == "target"}
        )
        if kind == "target":
            centre = int((onset + 0.32) * SR)
            width = int(0.09 * SR)
            bump = (12.0 * np.hanning(2 * width))[:, None].astype(np.float32)
            eeg[centre - width : centre + width, :] += bump
    stem = tmp_path / "neurofeedback-experiment-1"
    np.savez_compressed(
        f"{stem}.npz",
        eeg=eeg,
        sampling_rate=np.array(SR, dtype=np.int32),
        channels=np.array(CHANNELS),
    )
    metrics = [
        {
            "time": float(t),
            "phase": "feedback_1",
            "attention": 60.0,
            "flow": 55.0,
            "cognitive_load": 50.0,
            "relaxation": 40.0,
            "signal_quality": 95.0,
            "artifact": False,
            "reward": 0.5,
            "power_alpha": 0.3,
            "power_beta": 0.2,
            "power_theta": 0.25,
        }
        for t in range(duration)
    ]
    payload = {
        "participant": "P-test",
        "sampling_rate": SR,
        "channels": CHANNELS,
        "arrays_file": f"{stem.name}.npz",
        "events": events,
        "metrics": metrics,
        "task": {},
    }
    session = tmp_path / f"{stem.name}.json"
    session.write_text(json.dumps(payload))
    return session, events


def test_load_session_reads_arrays(tmp_path):
    session, _events = make_session(tmp_path)
    payload = load_session(session)
    assert payload["_eeg"].shape == (30 * SR, len(CHANNELS))


def test_scan_artifacts_detects_spike(tmp_path):
    eeg = realistic_eeg(30, seed=1).astype(np.float64)
    clean = scan_artifacts(eeg, SR)
    assert clean["artifact_fraction"] < 0.2
    assert clean["mean_quality"] > 80
    eeg[10 * SR : 10 * SR + 40, 0] += 450.0  # sustained excursion within detector design
    spiked = scan_artifacts(eeg, SR)
    assert spiked["artifact_fraction"] > clean["artifact_fraction"]
    assert spiked["flags"]


def test_spectral_summary_shape(tmp_path):
    eeg = realistic_eeg(20, seed=2).astype(np.float64)
    summary = spectral_summary(eeg, SR)
    assert summary["windows"] > 0
    assert set(summary["band_power"]) == {"delta", "theta", "alpha", "beta", "gamma"}
    assert len(summary["channel_power_mean"]) == len(CHANNELS)
    total = sum(summary["band_power"].values())
    assert 0.9 < total < 1.1  # relative power distribution


def test_process_recording_full_pipeline(tmp_path):
    session, _events = make_session(tmp_path)
    result = process_recording(session)
    assert result["duration_seconds"] == pytest.approx(30.0, abs=0.1)
    assert result["erp"]["epochs"] == 12
    assert result["erp"]["rejection_rate"] < 0.5
    p300 = [row for row in result["erp"]["summary"] if row["window"] == "P300"]
    target = next(row for row in p300 if row["event_type"] == "target")
    assert target["peak_amplitude_uv"] > 2.0
    assert "erp" in result["figures"]
    assert "review" in result["figures"]
    assert result["insights"]["performance_metrics"]


def test_annotations_merge_into_pipeline_events(tmp_path):
    session, _events = make_session(tmp_path)
    store = AnnotationStore.for_session(session)
    store.add(4.0, "eyes closed", kind="marker")
    store.save()
    result = process_recording(session)
    assert result["annotations"] == 1
    assert "eyes closed" in result["erp"]["event_types"]


def test_process_directory_batches(tmp_path):
    make_session(tmp_path)
    sub = tmp_path / "nested"
    sub.mkdir()
    make_session(sub)
    results = process_directory(tmp_path)
    assert len(results) == 2


def test_render_html_report_self_contained(tmp_path):
    session, _events = make_session(tmp_path)
    result = process_recording(session)
    page = render_html_report(result, generated=1700000000.0)
    assert "<html>" in page
    assert "data:image/png;base64," in page
    assert "P300" in page or "erp" in page.lower()
    assert "not validated clinical" in page
    assert "http" not in page.split("<body>")[1]  # no external assets in the body


def test_write_report_and_cli(tmp_path, capsys):
    session, _events = make_session(tmp_path)
    out = write_report(session)
    assert out.name.endswith("-report.html")
    assert out.exists()
    assert report_main([str(session)]) == 0
    assert report_main([str(tmp_path / "missing.json")]) == 1
    assert report_main([]) == 1
    assert report_main(["--help"]) == 0
