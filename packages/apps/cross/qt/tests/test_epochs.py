"""Epoching, ERP analysis, and segmentation contracts."""

from __future__ import annotations

import numpy as np

from open_emotiv.core.epochs import (
    EpochConfig,
    compute_erps,
    event_type_of,
    extract_epochs,
    render_erp_png,
    segment_recording,
    summarize_erps,
)

SR = 128
CHANNELS = ["AF3", "F7", "F3", "O1", "O2"]


def oddball_recording(n_trials: int = 20, noise: float = 2.0, seed: int = 3):
    """Synthetic EEG with a P300-like bump only after target events."""
    rng = np.random.default_rng(seed)
    duration = n_trials * 2 + 4
    eeg = rng.normal(0, noise, (duration * SR, len(CHANNELS)))
    events = []
    for trial in range(n_trials):
        kind = "target" if trial % 4 == 0 else "standard"
        onset = 2.0 + trial * 2.0
        events.append({"time": onset, "type": "stimulus", "value": kind})
        if kind == "target":
            centre = int((onset + 0.32) * SR)
            width = int(0.09 * SR)
            bump = 12.0 * np.hanning(2 * width)
            eeg[centre - width : centre + width, :] += bump[:, None]
    return eeg, events


def test_extract_epochs_shape_and_time_axis():
    eeg, events = oddball_recording()
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    expected_width = int(round((0.2 + 0.8) * SR))
    assert epoch_set.epochs.shape == (len(events), expected_width, len(CHANNELS))
    assert abs(epoch_set.times[0] - -0.2) <= 1 / SR  # sample-quantised onset
    assert abs(epoch_set.times[-1] - 0.8) <= 2 / SR
    assert len(epoch_set.labels) == len(events)
    assert epoch_set.rejection_rate == 0.0


def test_baseline_correction_centers_prestimulus():
    eeg, events = oddball_recording()
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    pre = epoch_set.times < 0
    assert abs(float(epoch_set.epochs[:, pre, :].mean())) < 1e-9


def test_event_type_filtering():
    eeg, events = oddball_recording()
    config = EpochConfig(event_types=("target",))
    epoch_set = extract_epochs(eeg, SR, events, config=config, channels=CHANNELS)
    assert set(epoch_set.labels) == {"target"}
    assert len(epoch_set.labels) == 5


def test_edges_are_skipped():
    eeg, _events = oddball_recording()
    events = [{"time": 0.05, "type": "x"}, {"time": 5.0, "type": "x"}]
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    assert len(epoch_set.labels) == 1


def test_artifact_rejection_drops_noisy_epochs():
    eeg, events = oddball_recording(n_trials=8)
    # Blast one trial with a huge artifact.
    spike_sample = int(6.3 * SR)
    eeg[spike_sample : spike_sample + 8, 0] += 400.0
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    assert sum(epoch_set.rejected) == 1
    assert epoch_set.rejection_rate == round(1 / len(events), 4)
    assert epoch_set.kept.shape[0] == len(events) - 1


def test_erp_recovers_injected_p300_for_targets_only():
    eeg, events = oddball_recording(n_trials=40)
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    erps = compute_erps(epoch_set, SR)
    assert set(erps) == {"standard", "target"}
    target_p300 = erps["target"].measurements["P300"]["O1"]
    standard_p300 = erps["standard"].measurements["P300"]["O1"]
    assert target_p300["amplitude_uv"] > 4.0
    assert 250 <= target_p300["latency_ms"] <= 450
    assert abs(standard_p300["amplitude_uv"]) < target_p300["amplitude_uv"] / 3
    assert erps["target"].count == 10
    assert erps["standard"].count == 30


def test_summarize_erps_rows():
    eeg, events = oddball_recording(n_trials=40)
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    rows = summarize_erps(compute_erps(epoch_set, SR))
    assert rows
    p300_rows = [row for row in rows if row["window"] == "P300"]
    assert {row["event_type"] for row in p300_rows} == {"standard", "target"}
    target = next(row for row in p300_rows if row["event_type"] == "target")
    assert target["peak_amplitude_uv"] > 4.0
    assert target["peak_channel"] in CHANNELS


def test_render_erp_png_nonempty():
    eeg, events = oddball_recording()
    epoch_set = extract_epochs(eeg, SR, events, channels=CHANNELS)
    png = render_erp_png(compute_erps(epoch_set, SR), epoch_set.times, CHANNELS)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 10_000
    assert render_erp_png({}, np.array([])) == b""


def test_segment_recording():
    eeg = np.arange(SR * 10 * 2, dtype=np.float64).reshape(SR * 10, 2)
    segments = [
        {"label": "rest", "start": 1.0, "end": 3.0},
        {"label": "task", "start": 3.0, "end": 5.0},
        {"label": "clipped", "start": 9.0, "end": 99.0},
        {"label": "empty", "start": 4.0, "end": 4.0},
    ]
    out = segment_recording(eeg, SR, segments)
    assert out["rest"].shape == (2 * SR, 2)
    assert out["task"].shape[0] == 2 * SR
    assert out["clipped"].shape[0] == SR  # clamped to recording end
    assert "empty" not in out
    # Rest segment content matches the source samples.
    assert np.array_equal(out["rest"][0], eeg[SR])


def test_event_type_preference_order():
    assert event_type_of({"trial_type": "a", "type": "b"}) == "a"
    assert event_type_of({"type": "stimulus"}) == "stimulus"
    assert event_type_of({}) == "event"


def test_empty_inputs_are_safe():
    epoch_set = extract_epochs(np.empty((0, 5)), SR, [{"time": 1.0}], channels=CHANNELS)
    assert epoch_set.epochs.size == 0
    assert compute_erps(epoch_set, SR) == {}
