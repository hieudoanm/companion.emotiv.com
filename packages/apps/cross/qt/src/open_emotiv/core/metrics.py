"""Band-power and neurofeedback metric computation."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from open_emotiv.core.indices import compute_indices
from open_emotiv.core.stream import CHANNELS, FRONTAL, OCCIPITAL

BANDS = {
    "delta": (1.0, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 13.0),
    "beta": (13.0, 30.0),
    "gamma": (30.0, 45.0),
}


@dataclass(frozen=True)
class MetricsSnapshot:
    attention: float
    flow: float
    cognitive_load: float
    relaxation: float
    band_power: dict[str, float]
    channel_power: dict[str, float]
    # Literature-derived index values (0–100 scaled) keyed by index name.
    indices: dict[str, float] = field(default_factory=dict)
    # Per-channel relative band power: band → channel → value — the spatially
    # resolved input the frequency-decomposed 3D visualization needs.
    channel_band_power: dict[str, dict[str, float]] = field(default_factory=dict)


def band_power_matrix(window: np.ndarray, sampling_rate: int) -> dict[str, np.ndarray]:
    """Compute relative band power for a channel-major EEG window."""
    x = np.asarray(window, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] < 16:
        return {name: np.zeros(x.shape[0] if x.ndim == 2 else 0) for name in BANDS}
    x = x - x.mean(axis=1, keepdims=True)
    tapered = x * np.hanning(x.shape[1])
    spectrum = np.abs(np.fft.rfft(tapered, axis=1)) ** 2
    freqs = np.fft.rfftfreq(x.shape[1], d=1.0 / sampling_rate)
    total = spectrum[:, 1:].sum(axis=1, keepdims=True) + 1e-12
    out: dict[str, np.ndarray] = {}
    for name, (lo, hi) in BANDS.items():
        mask = (freqs >= lo) & (freqs < hi)
        out[name] = spectrum[:, mask].sum(axis=1, keepdims=True) / total
    return out


def _indices(names: set[str]) -> list[int]:
    return [i for i, name in enumerate(CHANNELS) if name in names]


def _mean_band(power: dict[str, np.ndarray], band: str, indices: list[int] | None = None) -> float:
    values = np.asarray(power[band]).reshape(-1)
    if indices:
        values = values[indices]
    return float(np.mean(values)) if values.size else 0.0


def compute_metrics(window: np.ndarray, sampling_rate: int) -> MetricsSnapshot:
    """Estimate simple, explainable neurofeedback indices from relative band power."""
    power = band_power_matrix(window, sampling_rate)
    frontal = _indices(FRONTAL)
    occipital = _indices(OCCIPITAL)
    alpha_frontal = _mean_band(power, "alpha", frontal)
    theta_frontal = _mean_band(power, "theta", frontal)
    beta_frontal = _mean_band(power, "beta", frontal)
    alpha_occipital = _mean_band(power, "alpha", occipital)
    beta_all = _mean_band(power, "beta")
    theta_all = _mean_band(power, "theta")
    alpha_all = _mean_band(power, "alpha")
    gamma_all = _mean_band(power, "gamma")

    engagement_ratio = (beta_frontal + 0.015) / (alpha_frontal + theta_frontal + 0.025)
    attention = 100.0 / (1.0 + np.exp(-8.0 * (engagement_ratio - 0.45)))
    alpha_modulation = alpha_occipital / (alpha_frontal + alpha_occipital + 1e-9)
    relaxed_focus = 1.0 - abs(attention / 100.0 - 0.72)
    flow_composite = 0.48 * relaxed_focus + 0.32 * alpha_modulation + 0.20 * beta_all * 3.0
    flow = np.clip(100.0 * flow_composite, 0, 100)
    theta_burden = theta_frontal / (theta_all + alpha_all + 1e-9)
    load_composite = 0.68 * theta_burden + 0.32 * gamma_all * 2.2
    cognitive_load = np.clip(100.0 * load_composite, 0, 100)
    alpha_dominance = alpha_all / (alpha_all + beta_all + theta_all * 0.35 + 1e-9)
    relaxation = np.clip(100.0 * alpha_dominance, 0, 100)

    channel_power = {
        name: float(
            (power["beta"][i, 0] + 0.01) / (power["alpha"][i, 0] + power["theta"][i, 0] + 0.02)
        )
        for i, name in enumerate(CHANNELS)
    }
    indices = {name: reading.value for name, reading in compute_indices(power).items()}
    channel_band_power = {
        band: {name: round(float(power[band][i, 0]), 4) for i, name in enumerate(CHANNELS)}
        for band in BANDS
    }
    return MetricsSnapshot(
        attention=round(float(attention), 1),
        flow=round(float(flow), 1),
        cognitive_load=round(float(cognitive_load), 1),
        relaxation=round(float(relaxation), 1),
        band_power={name: round(float(np.mean(values)), 4) for name, values in power.items()},
        channel_power=channel_power,
        indices=indices,
        channel_band_power=channel_band_power,
    )
