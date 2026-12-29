"""Acquisition-boundary tests."""

import numpy as np

from emotive_eeg_desktop.core.stream import CHANNELS, RingBuffer, StreamConfig, SyntheticEEG


def test_synthetic_stream_shape_and_determinism():
    a = SyntheticEEG(StreamConfig(), seed=4).read()
    b = SyntheticEEG(StreamConfig(), seed=4).read()
    assert a.shape == (16, len(CHANNELS))
    np.testing.assert_allclose(a, b)


def test_ring_buffer_keeps_latest_samples():
    buf = RingBuffer(32, 2)
    buf.append(np.arange(64, dtype=float).reshape(32, 2))
    window = buf.window(16)
    assert window.shape == (2, 16)
    assert window[0, -1] == 62
