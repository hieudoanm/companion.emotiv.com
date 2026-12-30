"""Optional Lab Streaming Layer outlets for EEG and performance metrics."""

from __future__ import annotations

import numpy as np

from open_emotiv.core.stream import CHANNELS


def _pylsl():
    try:
        import pylsl
    except ImportError as exc:
        raise RuntimeError("pylsl is not installed; install the optional LSL extra") from exc
    return pylsl


class LSLEegOutlet:
    """Expose raw/preprocessed EEG to LSL consumers such as EEGLAB or PsychoPy."""

    def __init__(
        self,
        sampling_rate: int = 128,
        channels: tuple[str, ...] = tuple(CHANNELS),
        outlet=None,
    ) -> None:
        self.channels = tuple(channels)
        self.sampling_rate = sampling_rate
        if outlet is not None:
            self.outlet = outlet
            return
        pylsl = _pylsl()
        info = pylsl.StreamInfo(
            "Emotiv Companion EEG",
            "EEG",
            len(self.channels),
            sampling_rate,
            pylsl.cf_float32,
            "openemotiv-eeg",
        )
        labels = info.desc().append_child("channels")
        for name in self.channels:
            labels.append_child("channel").append_child_value("label", name)
        self.outlet = pylsl.StreamOutlet(info)

    def push_chunk(self, chunk: np.ndarray) -> None:
        data = np.asarray(chunk, dtype=np.float32)
        if data.size:
            self.outlet.push_chunk(data.tolist())


class LSLMetricsOutlet:
    """Expose attention/flow/load/relaxation/quality/reward as an LSL stream."""

    names = ("attention", "flow", "cognitive_load", "relaxation", "signal_quality", "reward")

    def __init__(self, outlet=None) -> None:
        if outlet is not None:
            self.outlet = outlet
            return
        pylsl = _pylsl()
        info = pylsl.StreamInfo(
            "Emotiv Companion Metrics",
            "Metrics",
            len(self.names),
            pylsl.IRREGULAR_RATE,
            pylsl.cf_float32,
            "openemotiv-metrics",
        )
        labels = info.desc().append_child("channels")
        for name in self.names:
            labels.append_child("channel").append_child_value("label", name)
        self.outlet = pylsl.StreamOutlet(info)

    def push(self, snapshot, signal_quality: float, reward: float) -> None:
        self.outlet.push_sample(
            [
                float(snapshot.attention),
                float(snapshot.flow),
                float(snapshot.cognitive_load),
                float(snapshot.relaxation),
                float(signal_quality),
                float(reward),
            ]
        )
