"""Literature-derived EEG indices — the honest answer to EmotivIQ.

EmotivIQ's performance metrics are proprietary, vendor-validated black boxes.
The open literature, however, contains decades of peer-reviewed spectral
indices with published methods and known validity boundaries. This module
implements the canonical set, each tagged with its citation and channel
requirements, so researchers can inspect exactly what is being measured.

Honesty contract: these are *literature-derived* indices, not vendor-validated
clinical measures. Normalization constants are population-dependent; the raw
ratio is exported alongside the scaled value so downstream analysis never
loses information.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from open_emotiv.core.stream import CHANNELS


@dataclass(frozen=True)
class IndexReading:
    """One literature-index measurement with full provenance."""

    value: float  # scaled 0–100 where the literature supports scaling
    raw: float  # the raw ratio/score exactly as published
    method: str  # formula in plain text
    citation: str  # primary literature source
    channels_complete: bool  # required channels were present


def _band(power: dict[str, np.ndarray], band: str, names: list[str]) -> float:
    indices = [i for i, ch in enumerate(CHANNELS) if ch in names]
    if not indices:
        return 0.0
    values = np.asarray(power[band]).reshape(-1)
    return float(np.mean(values[indices]))


def _sigmoid_scale(raw: float, midpoint: float, slope: float) -> float:
    return float(100.0 / (1.0 + np.exp(-slope * (raw - midpoint))))


FRONTAL_MIDLINE = ["AF3", "AF4", "F3", "F4"]
PARIETAL = ["P7", "P8"]


def engagement_index(power: dict[str, np.ndarray]) -> IndexReading:
    """Pope et al. (1995) engagement index: beta / (alpha + theta).

    Developed at NASA for vigilance in aviation tasks; higher values track
    active task engagement. Computed over frontal channels where the task
    effect concentrates.
    """
    beta = _band(power, "beta", FRONTAL_MIDLINE)
    alpha = _band(power, "alpha", FRONTAL_MIDLINE)
    theta = _band(power, "theta", FRONTAL_MIDLINE)
    raw = beta / (alpha + theta + 1e-9)
    # Relative-power units: ratios cluster near 0.3–1.2 in practice.
    value = float(np.clip(_sigmoid_scale(raw, 0.62, 5.0), 0, 100))
    return IndexReading(
        value=round(value, 1),
        raw=round(raw, 4),
        method="beta/(alpha+theta) over frontal channels",
        citation="Pope, Bogart & Bartolome (1995), Human Factors 37(3)",
        channels_complete=all(ch in CHANNELS for ch in FRONTAL_MIDLINE),
    )


def workload_index(power: dict[str, np.ndarray]) -> IndexReading:
    """Gevins & Smith (2003) workload index: frontal theta / parietal alpha.

    Frontal midline theta rises and parietal alpha suppresses as working
    memory load increases — one of the most replicated effects in
    neuroergonomics.
    """
    theta_frontal = _band(power, "theta", FRONTAL_MIDLINE)
    alpha_parietal = _band(power, "alpha", PARIETAL)
    raw = theta_frontal / (alpha_parietal + 1e-9)
    value = float(np.clip(_sigmoid_scale(raw, 0.95, 3.2), 0, 100))
    return IndexReading(
        value=round(value, 1),
        raw=round(raw, 4),
        method="frontal theta / parietal alpha",
        citation="Gevins & Smith (2003), NeuroImage 19(4)",
        channels_complete=all(ch in CHANNELS for ch in FRONTAL_MIDLINE + PARIETAL),
    )


def fatigue_index(power: dict[str, np.ndarray]) -> IndexReading:
    """Jap et al. (2009) fatigue ratio: (alpha + theta) / beta.

    Slow-wave dominance over beta is the standard spectral drowsiness/fatigue
    marker in driver and vigilance studies.
    """
    alpha = _band(power, "alpha", CHANNELS)
    theta = _band(power, "theta", CHANNELS)
    beta = _band(power, "beta", CHANNELS)
    raw = (alpha + theta) / (beta + 1e-9)
    value = float(np.clip(_sigmoid_scale(raw, 2.1, 1.6), 0, 100))
    return IndexReading(
        value=round(value, 1),
        raw=round(raw, 4),
        method="(alpha+theta)/beta over all channels",
        citation="Jap, Lal, Fischer & Bekiaris (2009), Expert Systems with Applications 36(4)",
        channels_complete=True,
    )


def frontal_alpha_asymmetry(power: dict[str, np.ndarray]) -> IndexReading:
    """Davidson (1998) frontal alpha asymmetry: ln(F4 alpha) − ln(F3 alpha).

    Because alpha indexes cortical idling, positive FAA indicates relatively
    greater left-frontal activity — the approach-motivation direction in
    Davidson's model. Reported raw in log units; the scaled value centers at
    50 for symmetric activity.
    """
    names = ["F3", "F4"]
    if not all(ch in CHANNELS for ch in names):
        return IndexReading(
            value=50.0,
            raw=0.0,
            method="ln(F4 alpha) − ln(F3 alpha)",
            citation="Davidson (1998), Cognition & Emotion 12(3)",
            channels_complete=False,
        )
    alpha_f3 = _band(power, "alpha", ["F3"])
    alpha_f4 = _band(power, "alpha", ["F4"])
    raw = float(np.log(alpha_f4 + 1e-9) - np.log(alpha_f3 + 1e-9))
    # Raw FAA typically spans ±0.5 in log units; map ±0.5 to roughly ±40 points.
    value = float(np.clip(50.0 + 80.0 * raw, 0, 100))
    return IndexReading(
        value=round(value, 1),
        raw=round(raw, 4),
        method="ln(F4 alpha) − ln(F3 alpha)",
        citation="Davidson (1998), Cognition & Emotion 12(3)",
        channels_complete=True,
    )


def arousal_index(power: dict[str, np.ndarray]) -> IndexReading:
    """Beta/alpha arousal ratio — a coarse activation marker.

    Deliberately simple and documented as such: high beta dominance over
    alpha tracks cortical activation but is also muscle-artifact-sensitive,
    so consumers should pair it with artifact gating.
    """
    beta = _band(power, "beta", CHANNELS)
    alpha = _band(power, "alpha", CHANNELS)
    raw = beta / (alpha + 1e-9)
    value = float(np.clip(_sigmoid_scale(raw, 0.55, 4.5), 0, 100))
    return IndexReading(
        value=round(value, 1),
        raw=round(raw, 4),
        method="beta/alpha over all channels (artifact-sensitive)",
        citation="Classic activation ratio; see Barry et al. (2007), IJ Psychophysiology 64(1)",
        channels_complete=True,
    )


INDEX_COMPUTERS = {
    "engagement": engagement_index,
    "workload": workload_index,
    "fatigue": fatigue_index,
    "faa": frontal_alpha_asymmetry,
    "arousal": arousal_index,
}


def compute_indices(power: dict[str, np.ndarray]) -> dict[str, IndexReading]:
    """All literature indices over one band-power matrix."""
    return {name: computer(power) for name, computer in INDEX_COMPUTERS.items()}


def index_rows(indices: dict[str, IndexReading]) -> list[dict]:
    """Flat rows for export and display — scaled, raw, method, citation."""
    return [
        {
            "index": name,
            "value": reading.value,
            "raw": reading.raw,
            "method": reading.method,
            "citation": reading.citation,
            "channels_complete": reading.channels_complete,
        }
        for name, reading in indices.items()
    ]
