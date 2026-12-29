"""Artifact detection and channel quality control for consumer EEG."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from emotive_eeg_desktop.core.metrics import band_power_matrix
from emotive_eeg_desktop.core.stream import CHANNELS, FRONTAL

FRONTAL_IDX = [i for i, name in enumerate(CHANNELS) if name in FRONTAL]


@dataclass
class ArtifactReport:
    artifact: bool = False
    amplitude: bool = False
    blink: bool = False
    emg: bool = False
    flatline_channels: list[str] = field(default_factory=list)
    dropout_channels: list[str] = field(default_factory=list)
    bad_fraction: float = 0.0
    quality: float = 100.0
    flags: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "artifact": self.artifact,
            "flags": self.flags,
            "bad_fraction": round(self.bad_fraction, 4),
            "quality": round(self.quality, 1),
            "flatline_channels": self.flatline_channels,
            "dropout_channels": self.dropout_channels,
        }


def detect_artifacts(
    window: np.ndarray,
    sampling_rate: int,
    amplitude_uv: float = 150.0,
    blink_uv: float = 90.0,
    emg_gamma_ratio: float = 0.42,
    flatline_std_uv: float = 0.5,
) -> ArtifactReport:
    """Classify a channel-major EEG window for common consumer-EEG artifacts."""
    report = ArtifactReport()
    x = np.asarray(window, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] < sampling_rate // 2:
        return report

    # High-amplitude excursions on any channel.
    over = np.abs(x) > amplitude_uv
    bad_fraction = float(np.mean(np.any(over, axis=0)))
    report.bad_fraction = bad_fraction
    if bad_fraction > 0.02:
        report.amplitude = True
        report.flags.append("amplitude")

    # Flatline / dropout channels: near-zero variance or stuck values.
    stds = x.std(axis=1)
    for index, name in enumerate(CHANNELS[: x.shape[0]]):
        if stds[index] < flatline_std_uv:
            if np.allclose(x[index], 0.0):
                report.dropout_channels.append(name)
            else:
                report.flatline_channels.append(name)
    if report.dropout_channels:
        report.flags.append("dropout")
    if report.flatline_channels:
        report.flags.append("flatline")

    # Blinks: large slow deflections common across frontal channels.
    frontal = x[FRONTAL_IDX] if x.shape[0] > max(FRONTAL_IDX) else x[:2]
    if frontal.shape[1] >= sampling_rate:
        half = frontal.shape[1] // 2
        drift = frontal[:, :half].mean(axis=1) - frontal[:, -half:].mean(axis=1)
        if np.mean(np.abs(drift)) > blink_uv * 0.5 and np.max(np.abs(drift)) > blink_uv:
            report.blink = True
            report.flags.append("blink")

    # EMG/muscle: elevated gamma relative power on temporal/frontal channels.
    power = band_power_matrix(x.astype(np.float32), sampling_rate)
    gamma = float(np.mean(power["gamma"]))
    beta = float(np.mean(power["beta"]))
    if gamma / (gamma + beta + 1e-9) > emg_gamma_ratio and gamma > 0.05:
        report.emg = True
        report.flags.append("emg")

    report.artifact = bool(
        report.amplitude or report.blink or report.emg or report.dropout_channels
    )
    penalty = (
        min(70.0, bad_fraction * 350.0)
        + 25.0 * report.blink
        + 20.0 * report.emg
        + 15.0 * len(report.dropout_channels)
        + 5.0 * len(report.flatline_channels)
    )
    report.quality = round(float(np.clip(100.0 - penalty, 0.0, 100.0)), 1)
    return report


def channel_quality(report: ArtifactReport) -> dict[str, str]:
    """Per-channel quality label for UI display."""
    out = {}
    for name in CHANNELS:
        if name in report.dropout_channels:
            out[name] = "dropout"
        elif name in report.flatline_channels:
            out[name] = "flatline"
        else:
            out[name] = "good"
    return out
