"""Signal-processing smoke tests."""

import numpy as np

from emotive_eeg_desktop.core.metrics import band_power_matrix, compute_metrics
from emotive_eeg_desktop.core.stream import CHANNELS


def test_band_power_matrix_returns_all_bands():
    t = np.arange(512) / 128
    data = np.asarray([np.sin(2 * np.pi * 10 * t) for _ in CHANNELS])
    power = band_power_matrix(data, 128)
    assert set(power) == {"delta", "theta", "alpha", "beta", "gamma"}
    assert np.mean(power["alpha"]) > 0.8


def test_compute_metrics_is_bounded():
    rng = np.random.default_rng(1)
    data = rng.normal(size=(len(CHANNELS), 512))
    snapshot = compute_metrics(data, 128)
    for value in (snapshot.attention, snapshot.flow, snapshot.cognitive_load, snapshot.relaxation):
        assert 0 <= value <= 100
    assert len(snapshot.channel_power) == len(CHANNELS)
