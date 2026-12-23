"""Spectrogram computation and rendering."""

import numpy as np
import pytest

from emotive_eeg_desktop.core.spectrogram import (
    FRONTAL,
    POSTERIOR,
    compute_spectrogram,
    render_spectrogram_png,
)
from emotive_eeg_desktop.core.stream import CHANNELS

SR = 128


def make_signal(seconds=30, freq=10.0, amplitude=10.0):
    rng = np.random.default_rng(0)
    t = np.arange(SR * seconds) / SR
    return np.stack(
        [amplitude * np.sin(2 * np.pi * freq * t) + rng.normal(0, 2, len(t)) for _ in range(14)]
    ).T


class TestComputeSpectrogram:
    def test_recovers_injected_frequency(self):
        power, freqs, times = compute_spectrogram(make_signal(freq=10.0), SR, CHANNELS, POSTERIOR)
        peak = freqs[power.mean(axis=1).argmax()]
        assert peak == pytest.approx(10.0, abs=1.0)

    def test_shapes_and_orientation(self):
        power, freqs, times = compute_spectrogram(make_signal(), SR, CHANNELS, FRONTAL)
        assert power.shape == (len(freqs), len(times))
        assert freqs.max() <= 45.0
        # Times are relative to now — the most recent window ends at ~0.
        assert times[-1] <= 0
        assert times[-1] > -1.0

    def test_db_units(self):
        power, _, _ = compute_spectrogram(make_signal(), SR, CHANNELS, FRONTAL)
        assert np.isfinite(power).all()

    def test_empty_input(self):
        power, freqs, times = compute_spectrogram(np.empty((0, 14)), SR, CHANNELS, FRONTAL)
        assert power.size == 0 and freqs.size == 0 and times.size == 0

    def test_short_input(self):
        power, _, _ = compute_spectrogram(make_signal(seconds=1)[: SR // 2], SR, CHANNELS, FRONTAL)
        assert power.size == 0

    def test_unknown_group(self):
        power, _, _ = compute_spectrogram(make_signal(), SR, CHANNELS, {"NOPE"})
        assert power.size == 0

    def test_alpha_stronger_in_posterior_injection(self):
        # Inject 10 Hz only into posterior channels — posterior panel must show
        # more alpha-band power than frontal.
        rng = np.random.default_rng(1)
        t = np.arange(SR * 30) / SR
        sig = rng.normal(0, 2, (len(t), 14))
        for i, name in enumerate(CHANNELS):
            if name in POSTERIOR:
                sig[:, i] += 10 * np.sin(2 * np.pi * 10 * t)
        frontal, freqs, _ = compute_spectrogram(sig, SR, CHANNELS, FRONTAL)
        posterior, _, _ = compute_spectrogram(sig, SR, CHANNELS, POSTERIOR)
        alpha = (freqs >= 8) & (freqs <= 13)
        assert posterior[alpha].mean() > frontal[alpha].mean() + 3.0


class TestRenderSpectrogram:
    def test_renders_png(self):
        png = render_spectrogram_png(make_signal(), SR, CHANNELS)
        assert png[:4] == b"\x89PNG"
        assert len(png) > 10_000

    def test_renders_empty_state(self):
        png = render_spectrogram_png(np.empty((0, 14)), SR, CHANNELS)
        assert png[:4] == b"\x89PNG"
