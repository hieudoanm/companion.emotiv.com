"""Frequency-domain analysis — Welch PSDs, alpha peak, coherence.

Five-band power summaries answer "how much"; this module answers "where in
frequency" and "how synchronized". Everything is standard, citable spectral
estimation — Welch averaged periodograms and magnitude-squared coherence —
implemented on scipy with the same honesty constraints as the rest of the
platform: methods are documented, parameters visible, no black boxes.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
from scipy import signal as scipy_signal

# Figure palette shared with the other matplotlib renderers.
FIG_COLORS = {
    True: {
        "bg": "#0B0D12",
        "grid": "#1C2029",
        "text": "#C4CAD6",
        "muted": "#78809A",
    },
    False: {
        "bg": "#FFFFFF",
        "grid": "#E3E6EC",
        "text": "#232733",
        "muted": "#78809A",
    },
}

CHANNEL_COLORS = [
    "#8b9cf9",
    "#4cc38a",
    "#e5c07b",
    "#e06c75",
    "#56b6c2",
    "#c678dd",
    "#98c379",
    "#d19a66",
    "#61afef",
    "#be5046",
    "#7fb5ca",
    "#a9b2c3",
    "#e8b86d",
    "#6c8ebf",
]


@dataclass
class PsdResult:
    """Welch power spectral densities for every channel."""

    freqs: np.ndarray  # (n_freqs,) Hz
    psds: np.ndarray  # (n_channels, n_freqs) µV²/Hz
    channels: list[str]
    alpha_peaks: dict[str, float] = field(default_factory=dict)  # Hz per channel
    alpha_peak_global: float = 0.0  # Hz — consensus across channels


@dataclass
class CoherenceResult:
    """Magnitude-squared coherence matrix at a reference frequency resolution."""

    matrix: np.ndarray  # (n_channels, n_channels), 0–1
    channels: list[str]
    band: str  # frequency band the matrix was averaged over
    band_range: tuple[float, float]


BANDS: dict[str, tuple[float, float]] = {
    "delta": (1.0, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 13.0),
    "beta": (13.0, 30.0),
    "gamma": (30.0, 45.0),
}


def compute_psds(
    data: np.ndarray,
    rate: float,
    channels: list[str],
    nperseg: int | None = None,
) -> PsdResult:
    """Welch PSD per channel plus individual alpha peak frequencies.

    The individual alpha peak (IAF) is one of the most robust single features
    in EEG — it shifts with age, fatigue, and cognitive state — so it deserves
    first-class measurement rather than a band average.
    """
    nperseg = nperseg or min(int(rate * 4), data.shape[-1])
    freqs, psds = scipy_signal.welch(data, fs=rate, nperseg=nperseg, axis=-1, scaling="density")
    result = PsdResult(freqs=freqs, psds=psds, channels=list(channels))
    alpha_mask = (freqs >= 7.0) & (freqs <= 14.0)
    if alpha_mask.any():
        # IAF per channel with enough resolution; global peak = median channel peak
        peaks = []
        for i, ch in enumerate(channels):
            window = psds[i][alpha_mask]
            peak_freq = float(freqs[alpha_mask][int(np.argmax(window))])
            result.alpha_peaks[ch] = peak_freq
            peaks.append(peak_freq)
        result.alpha_peak_global = float(np.median(peaks))
    return result


def compute_coherence(
    data: np.ndarray,
    rate: float,
    channels: list[str],
    band: str = "alpha",
) -> CoherenceResult:
    """Band-limited magnitude-squared coherence between every channel pair.

    Frequencies within the band are weighted by the pair's shared power (see
    below). Coherence here is a linear synchronization measure — high values
    do not imply directed influence or communication, only shared rhythmic
    content (which volume conduction alone can produce).
    """
    lo, hi = BANDS.get(band, BANDS["alpha"])
    n = data.shape[0]
    matrix = np.eye(n)
    # Coherence needs segment averaging to mean anything: a single segment
    # yields trivially-perfect coherence everywhere. Size segments so at
    # least four fit (scipy overlaps them 50%, giving ~7 averages).
    nperseg = min(int(rate * 4), max(32, data.shape[-1] // 4))
    # Power-weighted band coherence: uniform band-averaging dilutes narrowband
    # synchronization (a shared 10 Hz rhythm contributes almost nothing outside
    # 10 Hz, so the band mean collapses toward the noise floor). Weighting each
    # frequency by the geometric mean of the two channels' power concentrates
    # the measure where signal actually exists — coherence is meaningless where
    # there is nothing to synchronize.
    for i in range(n):
        pi_freqs, pi = scipy_signal.welch(data[i], fs=rate, nperseg=nperseg)
        for j in range(i + 1, n):
            freqs, coh = scipy_signal.coherence(data[i], data[j], fs=rate, nperseg=nperseg)
            _, pj = scipy_signal.welch(data[j], fs=rate, nperseg=nperseg)
            mask = (freqs >= lo) & (freqs <= hi)
            if not mask.any():
                continue
            weights = np.sqrt(pi[mask] * pj[mask]) + 1e-12
            value = float(np.sum(weights * coh[mask]) / np.sum(weights))
            matrix[i, j] = matrix[j, i] = float(np.clip(value, 0.0, 1.0))
    return CoherenceResult(matrix=matrix, channels=list(channels), band=band, band_range=(lo, hi))


def _mpl():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def render_psd_png(psd: PsdResult, dark: bool = True, size: tuple[int, int] = (980, 520)) -> bytes:
    """Per-channel PSD explorer figure with alpha peaks annotated."""
    plt = _mpl()
    pal = FIG_COLORS[dark]
    fig, ax = plt.subplots(figsize=(size[0] / 100, size[1] / 100), dpi=100)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])
    limit = psd.freqs <= 45.0
    for i, ch in enumerate(psd.channels):
        color = CHANNEL_COLORS[i % len(CHANNEL_COLORS)]
        ax.semilogy(
            psd.freqs[limit],
            psd.psds[i][limit] + 1e-3,
            color=color,
            lw=0.9,
            alpha=0.85,
            label=ch,
        )
    for band, (lo, hi) in BANDS.items():
        ax.axvspan(lo, hi, color=pal["grid"], alpha=0.18, lw=0)
        ax.text((lo + hi) / 2, ax.get_ylim()[1], band, color=pal["muted"], fontsize=7, ha="center")
    if psd.alpha_peak_global:
        ax.axvline(psd.alpha_peak_global, color="#e8eaf0", lw=0.8, ls="--", alpha=0.7)
        ax.text(
            psd.alpha_peak_global + 0.5,
            ax.get_ylim()[0] * 3,
            f"alpha peak {psd.alpha_peak_global:.1f} Hz",
            color=pal["text"],
            fontsize=8,
        )
    ax.set_title(
        "Welch power spectral density — per channel", color=pal["text"], fontsize=10, pad=10
    )
    ax.set_xlabel("frequency (Hz)", color=pal["text"], fontsize=9)
    ax.set_ylabel("power density (µV²/Hz)", color=pal["text"], fontsize=9)
    ax.tick_params(colors=pal["muted"], labelsize=8)
    for spine in ax.spines.values():
        spine.set_color(pal["grid"])
    ax.legend(
        loc="upper right",
        fontsize=6.5,
        ncol=4,
        frameon=False,
        labelcolor=pal["text"],
        columnspacing=0.9,
    )
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def render_coherence_png(
    result: CoherenceResult, dark: bool = True, size: tuple[int, int] = (560, 500)
) -> bytes:
    """Coherence matrix heatmap with channel labels."""
    plt = _mpl()
    pal = FIG_COLORS[dark]
    fig, ax = plt.subplots(figsize=(size[0] / 100, size[1] / 100), dpi=100)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])
    image = ax.imshow(result.matrix, cmap="inferno", vmin=0.0, vmax=1.0)
    ax.set_xticks(range(len(result.channels)), result.channels, rotation=90, fontsize=6.5)
    ax.set_yticks(range(len(result.channels)), result.channels, fontsize=6.5)
    ax.tick_params(colors=pal["muted"], length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    lo, hi = result.band_range
    ax.set_title(
        f"{result.band} coherence ({lo:.0f}–{hi:.0f} Hz) — linear synchronization",
        color=pal["text"],
        fontsize=8,
        pad=8,
    )
    bar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    bar.ax.tick_params(colors=pal["muted"], labelsize=7)
    bar.outline.set_edgecolor(pal["grid"])
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()
