"""Additional acquisition-boundary coverage."""

import sys
import types

import numpy as np
import pytest

from emotive_eeg_desktop.core.stream import (
    CHANNELS,
    LSLStream,
    RingBuffer,
    StreamConfig,
    SyntheticEEG,
)


def test_synthetic_streams_differ_across_seeds():
    a = SyntheticEEG(StreamConfig(), seed=1).read()
    b = SyntheticEEG(StreamConfig(), seed=2).read()
    assert not np.allclose(a, b)


def test_synthetic_attention_truth_bounded_and_evolving():
    stream = SyntheticEEG(StreamConfig(), seed=5)
    values = []
    for _ in range(200):
        stream.read()
        values.append(stream.attention_truth)
    assert all(0.05 <= v <= 0.98 for v in values)
    assert max(values) - min(values) > 0.1  # attention state drifts over time


def test_synthetic_artifact_injection_eventually_fires():
    stream = SyntheticEEG(StreamConfig(), seed=99)
    stream.rng = np.random.default_rng(0)
    # Force artifact probability by reading many chunks; peak amplitude should exceed baseline.
    peaks = []
    for _ in range(300):
        chunk = stream.read()
        peaks.append(float(np.abs(chunk).max()))
    assert max(peaks) > 60.0


def test_ring_buffer_window_larger_than_capacity():
    buf = RingBuffer(8, 2)
    buf.append(np.arange(16, dtype=float).reshape(8, 2))
    window = buf.window(64)  # clamps to capacity
    assert window.shape == (2, 8)


def test_ring_buffer_chunk_larger_than_capacity():
    buf = RingBuffer(4, 2)
    buf.append(np.arange(20, dtype=float).reshape(10, 2))
    window = buf.window(4)
    assert window[0, -1] == 18  # only the tail survives


def test_lsl_stream_missing_pylsl(monkeypatch):
    monkeypatch.setitem(sys.modules, "pylsl", None)
    with pytest.raises(RuntimeError, match="pylsl"):
        LSLStream()


def test_lsl_stream_no_streams(monkeypatch):
    fake = types.ModuleType("pylsl")
    fake.resolve_byprop = lambda *a, **k: []
    fake.StreamInlet = object
    monkeypatch.setitem(sys.modules, "pylsl", fake)
    with pytest.raises(RuntimeError, match="No LSL EEG stream"):
        LSLStream()


def test_lsl_stream_read_paths(monkeypatch):
    fake = types.ModuleType("pylsl")
    fake.resolve_byprop = lambda *a, **k: ["fake-stream"]

    class FakeInlet:
        def __init__(self, stream):
            self.calls = 0

        def pull_chunk(self, timeout, max_samples):
            self.calls += 1
            if self.calls == 1:
                return [], []  # empty chunk
            return [[float(i)] * 14 for i in range(max_samples)], [0.0] * max_samples

    fake.StreamInlet = FakeInlet
    monkeypatch.setitem(sys.modules, "pylsl", fake)
    stream = LSLStream()
    empty = stream.read()
    assert empty.shape == (0, len(CHANNELS))
    full = stream.read()
    assert full.shape == (stream.config.chunk_size, len(CHANNELS))
