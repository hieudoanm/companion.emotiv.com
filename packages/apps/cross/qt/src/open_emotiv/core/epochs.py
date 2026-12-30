"""Epoching, segmentation, and event-related potential (ERP) analysis.

Continuous EEG is segmented around time-locked events (stimulus onsets,
responses, external markers) into fixed-length epochs. Epochs are baseline
corrected, screened for artifacts, and averaged per event type to reveal
evoked responses — the foundation of ERP research workflows that tools like
EmotivPRO export to EEGLAB for. Everything here runs locally on open exports.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np

# Canonical ERP measurement windows (seconds relative to event onset).
ERP_WINDOWS = {
    "N100": (0.05, 0.15, "min"),
    "P200": (0.15, 0.25, "max"),
    "N200": (0.18, 0.30, "min"),
    "P300": (0.25, 0.50, "max"),
}

EVENT_TYPE_KEYS = ("trial_type", "value", "label")


@dataclass(frozen=True)
class EpochConfig:
    tmin: float = -0.2  # seconds relative to event onset
    tmax: float = 0.8
    baseline: tuple[float, float] = (-0.2, 0.0)
    reject_peak_to_peak_uv: float = 100.0  # 0 disables rejection
    event_types: tuple[str, ...] = ()  # empty = all events
    bandpass_hz: tuple[float, float] | None = (1.0, 30.0)  # standard ERP pre-filter


@dataclass
class EpochSet:
    """Extracted epochs with rejection bookkeeping."""

    epochs: np.ndarray  # (n_epochs, n_samples, n_channels), baseline corrected
    times: np.ndarray  # epoch time axis relative to onset, seconds
    labels: list[str]
    event_times: list[float]
    rejected: list[bool] = field(default_factory=list)
    channels: list[str] = field(default_factory=list)

    @property
    def kept(self) -> np.ndarray:
        if not self.rejected:
            return self.epochs
        keep = np.array([not r for r in self.rejected])
        return self.epochs[keep]

    @property
    def kept_labels(self) -> list[str]:
        if not self.rejected:
            return list(self.labels)
        return [label for label, drop in zip(self.labels, self.rejected, strict=True) if not drop]

    @property
    def rejection_rate(self) -> float:
        if not self.rejected:
            return 0.0
        return round(sum(self.rejected) / len(self.rejected), 4)


def _offline_bandpass(
    data: np.ndarray, sampling_rate: int, band: tuple[float, float]
) -> np.ndarray:
    """Zero-phase Butterworth band-pass — the standard offline ERP pre-filter.

    Zero-phase (`sosfiltfilt`) rather than the causal real-time filter: ERP
    latencies must not shift, and offline analysis can afford non-causality.
    Recordings too short for the filter padding pass through unfiltered.
    """
    from scipy.signal import butter, sosfiltfilt

    low, high = band
    sos = butter(4, [low, high], btype="bandpass", fs=sampling_rate, output="sos")
    padlen = 3 * (2 * sos.shape[0] + 1)
    if data.shape[0] <= padlen:
        return data
    try:
        return sosfiltfilt(sos, data, axis=0)
    except ValueError:
        return data


def event_type_of(event: dict) -> str:
    """Grouping label for an event.

    Explicit condition fields win (`trial_type` in BIDS exports, `value` in
    open.emotiv markers, `label` in API annotations). Task events fall back to
    their type qualified by target status so oddball/CPT ERPs split into
    target and standard averages automatically.
    """
    for key in EVENT_TYPE_KEYS:
        value = event.get(key)
        if value:
            return str(value)
    base = str(event.get("type", "event"))
    for key in ("target", "deviant"):
        if key in event:
            base += ":target" if event[key] else ":standard"
            break
    return base


def extract_epochs(
    eeg: np.ndarray,
    sampling_rate: int,
    events: list[dict],
    config: EpochConfig | None = None,
    channels: list[str] | None = None,
) -> EpochSet:
    """Cut baseline-corrected epochs around each event's `time` (seconds).

    Events that fall too close to the recording edges for the full window are
    skipped. Rejection uses a peak-to-peak amplitude screen on any channel,
    matching the simple artifact philosophy documented for the rest of the
    platform — it does not replace manual/ICA cleaning.
    """
    config = config or EpochConfig()
    data = np.asarray(eeg, dtype=np.float64)
    if data.ndim != 2 or data.shape[0] == 0:
        return EpochSet(np.empty((0, 0, 0)), np.empty(0), [], [], channels=channels or [])
    if config.bandpass_hz is not None:
        data = _offline_bandpass(data, sampling_rate, config.bandpass_hz)
    n_channels = data.shape[1]
    pre = int(round(-config.tmin * sampling_rate))
    post = int(round(config.tmax * sampling_rate))
    width = pre + post
    times = (np.arange(width) - pre) / sampling_rate
    base_lo = int(round((config.baseline[0] - config.tmin) * sampling_rate))
    base_hi = int(round((config.baseline[1] - config.tmin) * sampling_rate))
    base_hi = max(base_hi, base_lo + 1)

    wanted = set(config.event_types)
    epochs: list[np.ndarray] = []
    labels: list[str] = []
    event_times: list[float] = []
    rejected: list[bool] = []
    for event in events:
        onset = event.get("time", event.get("onset"))
        if onset is None:
            continue
        label = event_type_of(event)
        if wanted and label not in wanted:
            continue
        centre = int(round(float(onset) * sampling_rate))
        start, stop = centre - pre, centre + post
        if start < 0 or stop > data.shape[0]:
            continue
        epoch = data[start:stop, :].copy()
        baseline = epoch[base_lo:base_hi, :].mean(axis=0)
        epoch -= baseline
        drop = False
        if config.reject_peak_to_peak_uv > 0:
            ptp = epoch.max(axis=0) - epoch.min(axis=0)
            # Consumer-EEG reality: one bad electrode should not nuke the whole
            # epoch. Reject when the artifact is widespread (median channel
            # exceeds the threshold) or severe on any channel (3x threshold).
            widespread = float(np.median(ptp)) > config.reject_peak_to_peak_uv
            severe = bool((ptp > 3.0 * config.reject_peak_to_peak_uv).any())
            drop = widespread or severe
        epochs.append(epoch)
        labels.append(label)
        event_times.append(round(float(onset), 3))
        rejected.append(drop)

    if not epochs:
        return EpochSet(
            np.empty((0, width, n_channels)), times, [], [], channels=list(channels or [])
        )
    return EpochSet(
        np.stack(epochs),
        times,
        labels,
        event_times,
        rejected=rejected,
        channels=list(channels or []),
    )


@dataclass
class ERPResult:
    """Grand-average evoked response for one event type."""

    label: str
    count: int
    waveform: np.ndarray  # (n_samples, n_channels) mean across kept epochs
    measurements: dict[str, dict[str, dict[str, float]]]  # window -> channel -> amp/latency


def compute_erps(epoch_set: EpochSet, sampling_rate: int) -> dict[str, ERPResult]:
    """Average kept epochs per event type and measure canonical ERP windows."""
    results: dict[str, ERPResult] = {}
    kept = epoch_set.kept
    labels = epoch_set.kept_labels
    if kept.size == 0:
        return results
    for label in sorted(set(labels)):
        indices = [i for i, value in enumerate(labels) if value == label]
        group = kept[indices]
        waveform = group.mean(axis=0)
        measurements: dict[str, dict[str, dict[str, float]]] = {}
        for window_name, (lo, hi, polarity) in ERP_WINDOWS.items():
            mask = (epoch_set.times >= lo) & (epoch_set.times <= hi)
            if not mask.any():
                continue
            channel_rows: dict[str, dict[str, float]] = {}
            segment = waveform[mask, :]
            segment_times = epoch_set.times[mask]
            for channel_index in range(waveform.shape[1]):
                series = segment[:, channel_index]
                pick = int(np.argmin(series) if polarity == "min" else np.argmax(series))
                channel_name = (
                    epoch_set.channels[channel_index]
                    if channel_index < len(epoch_set.channels)
                    else f"ch{channel_index}"
                )
                channel_rows[channel_name] = {
                    "amplitude_uv": round(float(series[pick]), 3),
                    "latency_ms": round(float(segment_times[pick]) * 1000.0, 1),
                    "mean_uv": round(float(series.mean()), 3),
                }
            measurements[window_name] = channel_rows
        results[label] = ERPResult(label, len(indices), waveform, measurements)
    return results


def summarize_erps(erps: dict[str, ERPResult]) -> list[dict]:
    """Flat rows suitable for CSV export and API/QML models."""
    rows: list[dict] = []
    for label, result in sorted(erps.items()):
        for window, channels in result.measurements.items():
            if not channels:
                continue
            amps = [row["amplitude_uv"] for row in channels.values()]
            latencies = [row["latency_ms"] for row in channels.values()]
            strongest = max(channels.items(), key=lambda item: abs(item[1]["amplitude_uv"]))
            rows.append(
                {
                    "event_type": label,
                    "epochs": result.count,
                    "window": window,
                    "mean_amplitude_uv": round(float(np.mean(amps)), 3),
                    "peak_channel": strongest[0],
                    "peak_amplitude_uv": strongest[1]["amplitude_uv"],
                    "peak_latency_ms": round(float(np.mean(latencies)), 1),
                }
            )
    return rows


def segment_recording(
    eeg: np.ndarray, sampling_rate: int, segments: list[dict]
) -> dict[str, np.ndarray]:
    """Split continuous EEG into named segments.

    `segments` rows carry `label`, `start` and `end` in seconds — typically
    derived from phase or pair-of-marker boundaries in post-session review.
    """
    data = np.asarray(eeg, dtype=np.float64)
    out: dict[str, np.ndarray] = {}
    for segment in segments:
        label = str(segment.get("label", "segment"))
        start = int(round(float(segment.get("start", 0.0)) * sampling_rate))
        end = int(round(float(segment.get("end", 0.0)) * sampling_rate))
        start, end = max(0, start), min(data.shape[0], end)
        if end - start > 0:
            out[label] = data[start:end, :].copy()
    return out


def render_erp_png(
    erps: dict[str, ERPResult],
    times: np.ndarray,
    channels: list[str] | None = None,
    dark: bool = True,
    width: float = 9.8,
    height: float = 5.6,
) -> bytes:
    """Butterfly-plot ERP figure as PNG bytes; empty bytes when nothing to show."""
    if not erps or len(times) == 0:
        return b""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from open_emotiv.core.review import REVIEW_COLORS

    pal = REVIEW_COLORS[dark]
    plt.rcParams.update(
        {
            "figure.facecolor": pal["figure"],
            "axes.facecolor": pal["axes"],
            "axes.edgecolor": pal["edge"],
            "axes.labelcolor": pal["label"],
            "text.color": pal["text"],
            "xtick.color": pal["tick"],
            "ytick.color": pal["tick"],
            "font.size": 8.5,
        }
    )
    palette = ["#5AC8FA", "#B794F6", "#34D399", "#F5A97F", "#ED8796", "#7C8DB0"]
    labels = sorted(erps)
    fig, axes = plt.subplots(1, len(labels), figsize=(width, height), sharey=True)
    if len(labels) == 1:
        axes = [axes]
    fig.subplots_adjust(wspace=0.12, left=0.07, right=0.98, top=0.9, bottom=0.12)
    for axis, (label, color) in zip(axes, zip(labels, palette, strict=False), strict=False):
        result = erps[label]
        waveform = result.waveform
        n_channels = waveform.shape[1]
        for channel in range(n_channels):
            axis.plot(times * 1000.0, waveform[:, channel], color=color, lw=0.7, alpha=0.55)
        mean_global = waveform.mean(axis=1)
        axis.plot(times * 1000.0, mean_global, color=color, lw=1.8, label="global mean")
        axis.axvline(0, color=pal["tick"], lw=0.8, ls="--", alpha=0.7)
        axis.axhline(0, color=pal["tick"], lw=0.6, alpha=0.5)
        for window_name, (lo, hi, _p) in ERP_WINDOWS.items():
            if window_name in result.measurements:
                axis.axvspan(lo * 1000.0, hi * 1000.0, color=color, alpha=0.06, lw=0)
        axis.set_title(f"{label} (n={result.count})", fontsize=9, color=pal["text"])
        axis.set_xlabel("ms")
        axis.legend(fontsize=6.5, frameon=False, loc="upper right")
    axes[0].set_ylabel("amplitude (µV, baseline corrected)")
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110)
    plt.close(fig)
    return buffer.getvalue()
