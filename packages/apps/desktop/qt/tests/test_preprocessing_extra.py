"""Preprocessing edge-case coverage."""

import numpy as np

from emotive_eeg_desktop.core.preprocessing import (
    RealtimeBandpass,
    artifact_fraction,
    robust_clip,
)


def test_bandpass_empty_chunk_passthrough():
    filt = RealtimeBandpass(14, 128)
    empty = np.empty((0, 14), dtype=np.float32)
    out = filt.process(empty)
    assert out.shape == (0, 14)


def test_robust_clip_degenerate_inputs():
    assert robust_clip(np.array([])).size == 0
    one_dim = np.zeros(5)
    assert robust_clip(one_dim).shape == (5,)
    empty_cols = np.zeros((14, 0))
    assert robust_clip(empty_cols).shape == (14, 0)


def test_robust_clip_constant_channel_uses_minimum_scale():
    window = np.full((14, 256), 20.0, dtype=np.float32)
    window[0, 10] = 500.0  # MAD is zero -> minimum scale applies
    clean = robust_clip(window)
    assert clean[0, 10] <= 20.0 + 40.0


def test_artifact_fraction_degenerate():
    assert artifact_fraction(np.zeros((14, 0))) == 0.0
    assert artifact_fraction(np.array([1.0])) == 0.0


def test_artifact_fraction_all_bad():
    assert artifact_fraction(np.full((14, 128), 200.0)) == 1.0
