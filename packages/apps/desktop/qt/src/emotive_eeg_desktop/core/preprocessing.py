"""Causal real-time EEG preprocessing utilities."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt


class RealtimeBandpass:
    """Stateful causal band-pass filter for sample-major EEG chunks."""

    def __init__(self, channels: int, sampling_rate: int, low_hz=1.0, high_hz=45.0) -> None:
        self.sampling_rate = sampling_rate
        self.sos = butter(
            4,
            [low_hz, high_hz],
            btype="bandpass",
            fs=sampling_rate,
            output="sos",
        )
        self.channels = channels
        self.reset()

    def reset(self) -> None:
        self.state = np.zeros((self.sos.shape[0], 2, self.channels), dtype=np.float64)

    def process(self, chunk: np.ndarray) -> np.ndarray:
        if len(chunk) == 0:
            return np.asarray(chunk, dtype=np.float32)
        filtered, self.state = sosfilt(self.sos, chunk, axis=0, zi=self.state)
        return np.asarray(filtered, dtype=np.float32)


def robust_clip(window: np.ndarray, z_limit: float = 8.0, minimum_uv: float = 40.0) -> np.ndarray:
    """Clip isolated large artifacts using a per-channel robust amplitude scale."""
    x = np.asarray(window, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] == 0:
        return x
    median = np.median(x, axis=1, keepdims=True)
    mad = np.median(np.abs(x - median), axis=1, keepdims=True)
    scale = np.maximum(1.4826 * mad * z_limit, minimum_uv)
    return np.clip(x, median - scale, median + scale).astype(np.float32)


def artifact_fraction(window: np.ndarray, threshold_uv: float = 150.0) -> float:
    """Estimate the fraction of samples where any channel exceeds a simple artifact threshold."""
    x = np.asarray(window, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] == 0:
        return 0.0
    bad = np.any(np.abs(x) > threshold_uv, axis=0)
    return float(np.mean(bad))
