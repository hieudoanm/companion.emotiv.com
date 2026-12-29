"""Real-recording replay and preprocessing tests."""

import numpy as np

from emotive_eeg_desktop.core.preprocessing import RealtimeBandpass, robust_clip
from emotive_eeg_desktop.core.replay import ConditionReplay, bundled_recording
from emotive_eeg_desktop.core.stream import CHANNELS, StreamConfig


def test_bundled_stew_recording_contract():
    recording = bundled_recording("stew_sub12_low.npz")
    assert recording.data.shape == (19200, len(CHANNELS))
    assert np.isfinite(recording.data).all()
    chunk = recording.read()
    assert chunk.shape == (16, len(CHANNELS))


def test_condition_replay_switches_real_recordings():
    replay = ConditionReplay(StreamConfig())
    low = replay.read()
    replay.set_condition("high")
    high = replay.read()
    assert low.shape == high.shape == (16, len(CHANNELS))
    assert replay.condition == "high"
    assert not np.allclose(low, high)


def test_realtime_bandpass_attenuates_drift_and_preserves_alpha():
    rate = 128
    t = np.arange(512) / rate
    drift = np.tile(np.sin(2 * np.pi * 0.2 * t), (14, 1)).T
    alpha = np.tile(np.sin(2 * np.pi * 10 * t), (14, 1)).T
    filt = RealtimeBandpass(14, rate)
    drift_out = np.concatenate([filt.process(drift[i : i + 16]) for i in range(0, 512, 16)])
    filt.reset()
    alpha_out = np.concatenate([filt.process(alpha[i : i + 16]) for i in range(0, 512, 16)])
    assert drift_out[256:].std() < 0.02
    assert 0.65 < alpha_out[256:].std() < 0.75


def test_robust_clip_limits_sparse_artifacts():
    window = np.random.default_rng(2).normal(0, 10, (14, 512)).astype(np.float32)
    window[0, 100] = 800
    clean = robust_clip(window)
    assert abs(clean[0, 100]) < 200
