"""Artifact detection tests."""

import numpy as np

from emotive_eeg_desktop.core.artifacts import channel_quality, detect_artifacts
from emotive_eeg_desktop.core.stream import CHANNELS

FS = 128


def clean_window():
    t = np.arange(FS * 4) / FS
    return np.stack([12.0 * np.sin(2 * np.pi * 10 * t + i) for i in range(14)])


def test_clean_window_has_no_flags():
    report = detect_artifacts(clean_window(), FS)
    assert not report.artifact
    assert report.flags == []
    assert report.quality >= 99.0


def test_high_amplitude_spike_detected():
    x = clean_window()
    x[3, 100:140] += 400.0
    report = detect_artifacts(x, FS)
    assert report.amplitude
    assert report.artifact
    assert report.quality < 100.0


def test_blink_detected_on_frontal_channels():
    x = clean_window()
    frontal_rows = [0, 1, 2, 4, 9, 10, 11, 12, 13]
    ramp = np.linspace(0, 240, FS * 4)
    for row in frontal_rows:
        x[row] += ramp
    report = detect_artifacts(x, FS)
    assert report.blink


def test_emg_detected_with_high_gamma_noise():
    rng = np.random.default_rng(1)
    t = np.arange(FS * 4) / FS
    x = np.stack(
        [30.0 * np.sin(2 * np.pi * 38 * t + i) + rng.normal(0, 18, len(t)) for i in range(14)]
    )
    report = detect_artifacts(x, FS)
    assert report.emg
    assert "emg" in report.flags


def test_dropout_and_flatline_channels():
    x = clean_window()
    x[5] = 0.0
    x[7] = 30.0
    report = detect_artifacts(x, FS)
    assert CHANNELS[5] in report.dropout_channels
    assert CHANNELS[7] in report.flatline_channels
    quality = channel_quality(report)
    assert quality[CHANNELS[5]] == "dropout"
    assert quality[CHANNELS[7]] == "flatline"
    assert quality[CHANNELS[0]] == "good"
