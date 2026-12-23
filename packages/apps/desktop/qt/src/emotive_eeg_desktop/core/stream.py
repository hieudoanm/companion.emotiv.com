"""EEG acquisition boundary: ring buffer plus a deterministic synthetic source."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

CHANNELS = [
    "AF3",
    "F7",
    "F3",
    "FC5",
    "T7",
    "P7",
    "O1",
    "O2",
    "P8",
    "T8",
    "FC6",
    "F4",
    "F8",
    "AF4",
]

FRONTAL = {"AF3", "AF4", "F3", "F4", "F7", "F8", "FC5", "FC6"}
OCCIPITAL = {"O1", "O2", "P7", "P8"}


@dataclass(frozen=True)
class StreamConfig:
    sampling_rate: int = 128
    chunk_size: int = 16
    channels: tuple[str, ...] = tuple(CHANNELS)


class RingBuffer:
    """Fixed-size channel-major sample buffer."""

    def __init__(self, capacity: int, channels: int) -> None:
        self._data = np.zeros((channels, capacity), dtype=np.float32)
        self.capacity = capacity

    def append(self, chunk: np.ndarray) -> None:
        chunk = np.asarray(chunk, dtype=np.float32).T
        n = min(chunk.shape[1], self.capacity)
        self._data = np.roll(self._data, -n, axis=1)
        self._data[:, -n:] = chunk[:, -n:]

    def window(self, samples: int) -> np.ndarray:
        samples = min(samples, self.capacity)
        return self._data[:, -samples:].copy()


class SyntheticEEG:
    """Emotiv-like 14-channel simulator with slowly changing attention state."""

    def __init__(self, config: StreamConfig | None = None, seed: int = 7) -> None:
        self.config = config or StreamConfig()
        self.rng = np.random.default_rng(seed)
        self.sample_index = 0
        self.attention_truth = 0.62

    def read(self) -> np.ndarray:
        cfg = self.config
        n = cfg.chunk_size
        t = (self.sample_index + np.arange(n)) / cfg.sampling_rate
        self.sample_index += n
        seconds = self.sample_index / cfg.sampling_rate
        drift = 0.5 + 0.5 * np.sin(seconds * 0.11 + 0.8)
        task = 0.5 + 0.5 * np.sin(seconds * 0.031)
        self.attention_truth = float(np.clip(0.28 + 0.52 * drift + 0.18 * task, 0.05, 0.98))

        alpha_amp = 0.90 - 0.28 * self.attention_truth
        beta_amp = 0.12 + 0.38 * self.attention_truth
        theta_amp = 0.54 - 0.13 * self.attention_truth
        delta_amp = 0.48
        rows = []
        for index, name in enumerate(cfg.channels):
            spatial = 1.0 + 0.08 * np.sin(index * 1.7)
            frontal = 1.18 if name in FRONTAL else 0.92
            occipital = 1.18 if name in OCCIPITAL else 0.92
            alpha = alpha_amp * occipital * np.sin(2 * np.pi * 10.2 * t + index * 0.23)
            beta = beta_amp * frontal * np.sin(2 * np.pi * 19.5 * t + index * 0.31)
            theta = theta_amp * np.sin(2 * np.pi * 5.8 * t + index * 0.17)
            delta = delta_amp * np.sin(2 * np.pi * 2.4 * t + index * 0.11)
            noise = self.rng.normal(0, 0.18, n)
            signal = (alpha + beta + theta + delta + noise) * 9.0 * spatial
            if self.rng.random() < 0.012:
                signal += self.rng.normal(0, 55, n) * np.hanning(n)
            rows.append(signal)
        return np.asarray(rows, dtype=np.float32).T


class LSLStream:
    """Optional Lab Streaming Layer inlet for hardware-driven operation."""

    def __init__(self, config: StreamConfig | None = None) -> None:
        self.config = config or StreamConfig()
        try:
            from pylsl import StreamInlet, resolve_byprop
        except ImportError as exc:
            raise RuntimeError("pylsl is not installed; install the optional LSL extra") from exc
        streams = resolve_byprop("type", "EEG", timeout=3)
        if not streams:
            raise RuntimeError("No LSL EEG stream found")
        self.inlet = StreamInlet(streams[0])

    def read(self) -> np.ndarray:
        chunk, _timestamps = self.inlet.pull_chunk(timeout=0.0, max_samples=self.config.chunk_size)
        if not chunk:
            return np.zeros((0, len(self.config.channels)), dtype=np.float32)
        return np.asarray(chunk, dtype=np.float32)[:, : len(self.config.channels)]
