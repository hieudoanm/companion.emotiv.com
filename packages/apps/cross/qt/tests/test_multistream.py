"""Multi-headset synchronized acquisition contracts."""

import numpy as np
import pytest

from open_emotiv.core.multistream import HeadsetMember, MultiHeadsetSource, dual_replay_group
from open_emotiv.core.stream import CHANNELS


class ScriptedSource:
    """A source returning scripted chunks, simulating dropout and death."""

    def __init__(self, chunks, fail_after=None):
        self.chunks = list(chunks)
        self.fail_after = fail_after
        self.reads = 0
        self.resets = 0

    def read(self):
        self.reads += 1
        if self.fail_after is not None and self.reads > self.fail_after:
            raise RuntimeError("headset disconnected")
        if not self.chunks:
            return np.empty((0, len(CHANNELS)))
        return self.chunks.pop(0)

    def reset(self):
        self.resets += 1


N_CHANNELS = len(CHANNELS)


def full(value, samples=16, channels=N_CHANNELS):
    return np.full((samples, channels), value, dtype=np.float32)


def make_group(a, b):
    return MultiHeadsetSource([HeadsetMember("A", a), HeadsetMember("B", b)])


def test_requires_at_least_two_headsets():
    with pytest.raises(ValueError, match="at least two"):
        MultiHeadsetSource([HeadsetMember("solo", ScriptedSource([]))])


def test_duplicate_labels_rejected():
    with pytest.raises(ValueError, match="unique"):
        MultiHeadsetSource(
            [HeadsetMember("A", ScriptedSource([])), HeadsetMember("A", ScriptedSource([]))]
        )


def test_merged_channels_are_prefix_qualified():
    group = make_group(ScriptedSource([]), ScriptedSource([]))
    names = group.merged_channels
    assert len(names) == 2 * len(CHANNELS)
    assert names[0] == "A:AF3"
    assert names[len(CHANNELS)] == "B:AF3"
    assert len(set(names)) == len(names)  # no column is ever ambiguous


def test_aligned_merge_preserves_sample_positions():
    a = ScriptedSource([full(1.0)])
    b = ScriptedSource([full(2.0)])
    group = make_group(a, b)
    wide = group.read()
    assert wide.shape == (16, 28)
    left, right = group.split(wide)["A"], group.split(wide)["B"]
    assert np.all(left == 1.0)
    assert np.all(right == 2.0)


def test_short_read_is_nan_padded_never_shifted():
    """A headset returning fewer samples must not corrupt time alignment."""
    a = ScriptedSource([full(1.0)])
    b = ScriptedSource([full(2.0, samples=6)])  # 10 samples short
    group = make_group(a, b)
    wide = group.read()
    assert wide.shape == (16, 28)
    left, right = group.split(wide)["A"], group.split(wide)["B"]
    assert np.isfinite(left).all()  # healthy headset unaffected
    assert np.isfinite(right[:6]).all()
    assert np.isnan(right[6:]).all()  # deficit is NaN dropout, not shifted data
    assert group.stats.deficits["B"] == 10
    assert group.stats.deficits["A"] == 0


def test_dead_headset_does_not_kill_group():
    a = ScriptedSource([full(1.0), full(1.0)])
    b = ScriptedSource([full(2.0)], fail_after=1)
    group = make_group(a, b)
    first = group.read()
    assert np.isfinite(first).all()
    second = group.read()  # B raises — padded with NaN dropout
    left, right = group.split(second)["A"], group.split(second)["B"]
    assert np.isfinite(left).all()
    assert np.isnan(right).all()
    assert group.stats.empty_reads["B"] == 1


def test_dropout_fraction_accounting():
    a = ScriptedSource([full(1.0)] * 4)
    b = ScriptedSource([full(2.0, samples=8)] * 4)  # half of every chunk missing
    group = make_group(a, b)
    for _ in range(4):
        group.read()
    assert group.stats.dropout_fraction("B") == pytest.approx(0.5)
    assert group.stats.dropout_fraction("A") == pytest.approx(0.0)


def test_quality_by_headset_reflects_dropout():
    a = ScriptedSource([full(1.0)])
    b = ScriptedSource([full(2.0, samples=8)])
    group = make_group(a, b)
    quality = group.quality_by_headset(group.read())
    assert quality["A"] == 1.0
    assert quality["B"] == pytest.approx(0.5)


def test_reset_restores_sources_and_stats():
    a = ScriptedSource([full(1.0, samples=8)])
    b = ScriptedSource([full(2.0)])
    group = make_group(a, b)
    group.read()
    assert group.stats.samples_expected > 0
    group.reset()
    assert a.resets == 1 and b.resets == 1
    assert group.stats.samples_expected == 0
    assert group.stats.deficits["A"] == 0


def test_split_roundtrip_with_real_signals():
    rng = np.random.default_rng(3)
    x = rng.standard_normal((16, 14)).astype(np.float32)
    y = rng.standard_normal((16, 14)).astype(np.float32)
    group = make_group(ScriptedSource([x.copy()]), ScriptedSource([y.copy()]))
    wide = group.read()
    left, right = group.split(wide)["A"], group.split(wide)["B"]
    np.testing.assert_allclose(left, x)
    np.testing.assert_allclose(right, y)


def test_dual_replay_group_streams_real_independent_signals():
    group = dual_replay_group()
    assert group.headset_count == 2
    first = group.read()
    assert first.shape == (16, 28)
    parts = group.split(first)
    left, right = parts["H1"], parts["H2"]
    assert np.isfinite(left).all() and np.isfinite(right).all()
    # the two headsets carry genuinely different signals (real recordings, offset)
    assert not np.allclose(left, right)
    # both are real human EEG amplitude, not synthetic noise
    assert 1.0 < float(np.std(left)) < 200.0


def test_multi_read_synchronization_over_time():
    """Chunks stay sample-aligned across many reads — sync is structural."""
    a = ScriptedSource([full(float(i)) for i in range(10)])
    b = ScriptedSource([full(100.0 + i) for i in range(10)])
    group = make_group(a, b)
    for i in range(10):
        wide = group.read()
        left, right = group.split(wide)["A"], group.split(wide)["B"]
        assert np.all(left == float(i))
        assert np.all(right == 100.0 + i)
    assert group.stats.deficits["A"] == 0
