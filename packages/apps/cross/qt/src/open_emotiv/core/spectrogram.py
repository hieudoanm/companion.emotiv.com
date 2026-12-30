"""Scrolling time-frequency spectrogram computation and rendering.

The spectrogram is the most diagnostic single view of an EEG session: alpha
modulation, muscle contamination, dropouts and phase differences are all
visible at a glance, where band-power time series alone hide them.
"""

from __future__ import annotations

import io

import numpy as np

# Channel groups for the two rendered panels — frontal engagement versus
# posterior alpha, the two dominant neurofeedback literatures.
FRONTAL = {"AF3", "AF4", "F3", "F4", "F7", "F8", "FC5", "FC6"}
POSTERIOR = {"O1", "O2", "P7", "P8", "T7", "T8"}


def compute_spectrogram(
    samples: np.ndarray,
    sampling_rate: int,
    channels: list[str],
    group: set[str],
    window_seconds: float = 1.0,
    overlap: float = 0.75,
    max_freq: float = 45.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """STFT power matrix (dB) for the mean signal of a channel group.

    Returns (power_db, freqs, times); power_db has shape (freqs, times).
    """
    idx = [i for i, name in enumerate(channels) if name in group]
    if not idx or len(samples) < sampling_rate:
        return np.empty((0, 0)), np.empty(0), np.empty(0)
    signal = samples[:, idx].mean(axis=1)
    nperseg = int(window_seconds * sampling_rate)
    hop = max(1, int(nperseg * (1 - overlap)))
    n_windows = 1 + max(0, (len(signal) - nperseg) // hop)
    if n_windows < 1:
        return np.empty((0, 0)), np.empty(0), np.empty(0)
    window = np.hanning(nperseg)
    frames = np.stack([signal[i * hop : i * hop + nperseg] * window for i in range(n_windows)])
    spectrum = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(nperseg, 1 / sampling_rate)
    keep = freqs <= max_freq
    power = spectrum[:, keep].T
    power_db = 10.0 * np.log10(power + 1e-12)
    times = np.arange(n_windows) * hop / sampling_rate + window_seconds / 2
    # Times relative to the end of the buffer (0 = now, negative = past).
    times = times - len(signal) / sampling_rate
    return power_db, freqs[keep], times


FIG_COLORS = {
    True: {
        "bg": "#0B0D12",
        "title": "#F8FAFC",
        "text": "#9AA4B2",
        "muted": "#697386",
        "spine": "#232936",
    },
    False: {
        "bg": "#FFFFFF",
        "title": "#12151C",
        "text": "#4B5261",
        "muted": "#8A92A2",
        "spine": "#DDE1E9",
    },
}


def render_spectrogram_png(
    samples: np.ndarray,
    sampling_rate: int,
    channels: list[str],
    size: tuple[int, int] = (980, 420),
    dark: bool = True,
) -> bytes:
    """Render frontal + posterior time-frequency heatmaps as a dark-theme PNG."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    width, height = size
    pal = FIG_COLORS[dark]
    fig, axes = plt.subplots(
        1, 2, figsize=(width / 100, height / 100), dpi=100, facecolor=pal["bg"]
    )
    panels = [
        ("Frontal (AF3/AF4/F3/F4/F7/F8/FC5/FC6)", FRONTAL),
        ("Posterior (O1/O2/P7/P8/T7/T8)", POSTERIOR),
    ]
    for ax, (title, group) in zip(axes, panels, strict=True):
        power_db, freqs, times = compute_spectrogram(samples, sampling_rate, channels, group)
        ax.set_facecolor(pal["bg"])
        if power_db.size == 0:
            ax.text(
                0.5,
                0.5,
                "collecting…",
                color=pal["muted"],
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
        else:
            floor, ceil = np.percentile(power_db, [5, 98])
            mesh = ax.pcolormesh(
                times,
                freqs,
                power_db,
                shading="auto",
                cmap="inferno",
                vmin=floor,
                vmax=ceil,
            )
            colorbar = fig.colorbar(mesh, ax=ax, pad=0.02)
            colorbar.ax.tick_params(colors=pal["muted"], labelsize=6)
            colorbar.outline.set_edgecolor(pal["spine"])
            colorbar.set_label("power (dB)", color=pal["text"], fontsize=7)
        ax.set_title(title, color=pal["title"], fontsize=8, pad=5)
        ax.set_xlabel("seconds before now", color=pal["text"], fontsize=7)
        ax.set_ylabel("Hz", color=pal["text"], fontsize=7)
        ax.tick_params(colors=pal["muted"], labelsize=6)
        for spine in ax.spines.values():
            spine.set_color(pal["spine"])
    fig.tight_layout(pad=1.2)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()
