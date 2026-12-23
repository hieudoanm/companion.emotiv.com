"""Real Emotiv EPOC recordings replayed through the acquisition boundary."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

import numpy as np

from emotive_eeg_desktop.core.stream import CHANNELS, StreamConfig

DATA_PACKAGE = "emotive_eeg_desktop.data"


class RecordedEEG:
    """Looping sample-major recording with the same interface as a live source."""

    def __init__(
        self, data: np.ndarray, config: StreamConfig | None = None, label="recording"
    ) -> None:
        self.data = np.asarray(data, dtype=np.float32)
        if self.data.ndim != 2 or self.data.shape[1] != len(CHANNELS):
            raise ValueError(f"{label} must have shape (samples, {len(CHANNELS)})")
        self.config = config or StreamConfig()
        self.label = label
        self.position = 0
        self.samples_read = 0

    @classmethod
    def from_npz(cls, path: str | Path, config: StreamConfig | None = None) -> RecordedEEG:
        with np.load(path, allow_pickle=False) as payload:
            data = payload["eeg"]
            rate = int(payload["sampling_rate"])
            channels = [str(x) for x in payload["channels"].tolist()]
        if rate != (config or StreamConfig()).sampling_rate:
            raise ValueError(f"Unsupported sampling rate {rate}")
        if channels != CHANNELS:
            raise ValueError("Recording channel order does not match the Emotiv EPOC montage")
        return cls(data, config=config, label=Path(path).stem)

    def reset(self) -> None:
        self.position = 0
        self.samples_read = 0

    def read(self) -> np.ndarray:
        count = self.config.chunk_size
        end = self.position + count
        if end <= len(self.data):
            chunk = self.data[self.position : end]
        else:
            first = self.data[self.position :]
            second = self.data[: end - len(self.data)]
            chunk = np.concatenate([first, second], axis=0)
        self.position = end % len(self.data)
        self.samples_read += count
        return np.asarray(chunk, dtype=np.float32)


def bundled_recording(name: str, config: StreamConfig | None = None) -> RecordedEEG:
    path = files(DATA_PACKAGE).joinpath(name)
    with path.open("rb") as handle, np.load(handle, allow_pickle=False) as payload:
        data = payload["eeg"].copy()
        rate = int(payload["sampling_rate"])
        channels = [str(x) for x in payload["channels"].tolist()]
    cfg = config or StreamConfig()
    if rate != cfg.sampling_rate or channels != CHANNELS:
        raise ValueError(f"Bundled recording {name} does not match the stream configuration")
    return RecordedEEG(data, cfg, label=name.removesuffix(".npz"))


class ConditionReplay:
    """Switch between low-workload and high-workload real recordings."""

    def __init__(self, config: StreamConfig | None = None, subject: int = 12) -> None:
        cfg = config or StreamConfig()
        prefix = f"stew_sub{subject:02d}"
        self.sources = {
            "low": bundled_recording(f"{prefix}_low.npz", cfg),
            "high": bundled_recording(f"{prefix}_high.npz", cfg),
        }
        self.condition = "low"

    def set_condition(self, condition: str) -> None:
        if condition not in self.sources:
            raise ValueError(f"Unknown replay condition {condition!r}")
        self.condition = condition

    def read(self) -> np.ndarray:
        return self.sources[self.condition].read()

    def reset(self) -> None:
        for source in self.sources.values():
            source.reset()
        self.condition = "low"
