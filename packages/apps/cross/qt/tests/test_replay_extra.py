"""Recorded-replay validation and edge-case coverage."""

import numpy as np
import pytest

from emotive_eeg_desktop.core.replay import (
    ConditionReplay,
    RecordedEEG,
    bundled_recording,
)
from emotive_eeg_desktop.core.stream import CHANNELS, StreamConfig


def test_recorded_eeg_rejects_wrong_shape():
    with pytest.raises(ValueError, match="shape"):
        RecordedEEG(np.zeros((100, 5), dtype=np.float32))
    with pytest.raises(ValueError):
        RecordedEEG(np.zeros(10, dtype=np.float32))


def test_recorded_eeg_circular_wrap_and_reset():
    data = np.arange(10 * len(CHANNELS), dtype=np.float32).reshape(10, len(CHANNELS))
    recording = RecordedEEG(data)
    recording.position = 6
    chunk = recording.read()  # needs 16 samples from position 6 in a 10-sample buffer
    assert chunk.shape == (16, len(CHANNELS))
    np.testing.assert_array_equal(chunk[:4], data[6:])
    np.testing.assert_array_equal(chunk[4:14], data)  # full extra wrap
    np.testing.assert_array_equal(chunk[14:], data[:2])
    recording.reset()
    assert recording.position == 0
    assert recording.samples_read == 0


def test_from_npz_roundtrip(tmp_path):
    data = np.random.default_rng(0).normal(0, 10, (256, len(CHANNELS))).astype(np.float32)
    path = tmp_path / "rec.npz"
    np.savez_compressed(
        path,
        eeg=data,
        sampling_rate=np.array(128, dtype=np.int32),
        channels=np.array(CHANNELS),
    )
    recording = RecordedEEG.from_npz(path)
    np.testing.assert_allclose(recording.data, data)
    assert recording.label == "rec"


def test_from_npz_rejects_wrong_rate(tmp_path):
    path = tmp_path / "bad-rate.npz"
    np.savez_compressed(
        path,
        eeg=np.zeros((256, 14), dtype=np.float32),
        sampling_rate=np.array(256, dtype=np.int32),
        channels=np.array(CHANNELS),
    )
    with pytest.raises(ValueError, match="sampling rate"):
        RecordedEEG.from_npz(path)


def test_from_npz_rejects_wrong_channels(tmp_path):
    path = tmp_path / "bad-channels.npz"
    np.savez_compressed(
        path,
        eeg=np.zeros((256, 14), dtype=np.float32),
        sampling_rate=np.array(128, dtype=np.int32),
        channels=np.array(["X"] * 14),
    )
    with pytest.raises(ValueError, match="channel order"):
        RecordedEEG.from_npz(path)


def test_condition_replay_rejects_unknown_condition():
    replay = ConditionReplay(StreamConfig())
    with pytest.raises(ValueError, match="Unknown replay condition"):
        replay.set_condition("impossible")


def test_condition_replay_reset_restores_low():
    replay = ConditionReplay(StreamConfig())
    replay.set_condition("high")
    replay.read()
    replay.reset()
    assert replay.condition == "low"
    assert replay.sources["low"].position == 0


def test_bundled_recording_label():
    recording = bundled_recording("stew_sub12_high.npz")
    assert recording.label == "stew_sub12_high"
