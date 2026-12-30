"""Batch processing pipeline for recorded sessions.

EmotivPRO advertises cloud processing — "choose your pipeline, results in
minutes, generate your reports". open.emotiv implements the same workflow
locally: point the pipeline at one session export or a whole folder and get
artifact scans, spectral summaries, ERP analyses, insights, and figures back
without uploading anything.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from open_emotiv.core.annotations import AnnotationStore
from open_emotiv.core.artifacts import detect_artifacts
from open_emotiv.core.compare import compare_variants, render_comparison_png
from open_emotiv.core.epochs import (
    EpochConfig,
    compute_erps,
    extract_epochs,
    render_erp_png,
    summarize_erps,
)
from open_emotiv.core.insights import generate_session_insights
from open_emotiv.core.metrics import compute_metrics
from open_emotiv.core.preprocessing import RealtimeBandpass, robust_clip
from open_emotiv.core.response import response_summary_rows, stimulus_responses
from open_emotiv.core.review import render_review_png
from open_emotiv.core.stream import CHANNELS

EPOCH_EVENT_TYPES = ("stimulus_started", "marker", "annotation")


@dataclass
class PipelineConfig:
    spectral: bool = True
    artifacts: bool = True
    erp: bool = True
    insights: bool = True
    epoch_config: EpochConfig = field(default_factory=EpochConfig)
    window_seconds: float = 4.0


def load_session(session_json: str | Path) -> dict:
    """Load a session export and its raw EEG array sibling."""
    path = Path(session_json)
    payload = json.loads(path.read_text())
    arrays = path.with_name(payload.get("arrays_file", ""))
    eeg = np.empty((0, len(CHANNELS)))
    if payload.get("arrays_file") and arrays.exists():
        with np.load(arrays) as bundle:
            eeg = bundle["eeg"].astype(np.float64)
    payload["_eeg"] = eeg
    payload["_path"] = path
    return payload


def scan_artifacts(eeg: np.ndarray, sampling_rate: int, window_seconds: float = 4.0) -> dict:
    """Slide the artifact detector over the whole recording in windows."""
    if eeg.shape[0] < sampling_rate:
        return {"windows": 0, "artifact_fraction": 0.0, "mean_quality": 100.0, "flags": {}}
    width = int(window_seconds * sampling_rate)
    step = width // 2
    qualities: list[float] = []
    artifact_windows = 0
    flag_counts: dict[str, int] = {}
    total = 0
    for start in range(0, eeg.shape[0] - width + 1, step):
        window = eeg[start : start + width, :].T
        report = detect_artifacts(window, sampling_rate)
        qualities.append(report.quality)
        total += 1
        if report.artifact:
            artifact_windows += 1
        for flag in report.flags:
            flag_counts[flag] = flag_counts.get(flag, 0) + 1
    return {
        "windows": total,
        "artifact_fraction": round(artifact_windows / total, 4) if total else 0.0,
        "mean_quality": round(float(np.mean(qualities)), 2) if qualities else 100.0,
        "min_quality": round(float(min(qualities)), 2) if qualities else 100.0,
        "flags": flag_counts,
    }


def spectral_summary(eeg: np.ndarray, sampling_rate: int) -> dict:
    """Whole-recording band-power distribution and per-channel power."""
    if eeg.shape[0] < sampling_rate * 2:
        return {}
    band_power: dict[str, list[float]] = {
        name: [] for name in ("delta", "theta", "alpha", "beta", "gamma")
    }
    channel_power = np.zeros(eeg.shape[1])
    width = sampling_rate * 4
    step = width // 2
    count = 0
    bandpass = RealtimeBandpass(eeg.shape[1], sampling_rate)
    count = 0
    for start in range(0, eeg.shape[0] - width + 1, step):
        filtered = bandpass.process(eeg[start : start + width, :])
        if filtered.shape[0] < sampling_rate:
            continue
        clean = robust_clip(filtered.T)
        snapshot = compute_metrics(clean, sampling_rate)
        for name, value in snapshot.band_power.items():
            if name in band_power:
                band_power[name].append(float(value))
        channel_power += np.asarray(list(snapshot.channel_power.values())[: eeg.shape[1]])
        count += 1
    if not count:
        return {}
    return {
        "windows": count,
        "band_power": {
            name: round(float(np.mean(values)), 5) for name, values in band_power.items() if values
        },
        "channel_power_mean": np.round(channel_power / count, 5).tolist(),
    }


def erp_analysis(
    eeg: np.ndarray,
    sampling_rate: int,
    events: list[dict],
    config: EpochConfig,
    channels: list[str],
) -> dict:
    """Epoch every epochable event category and average per type."""
    candidates = [
        event
        for event in events
        if event.get("type") in EPOCH_EVENT_TYPES or event.get("value") or event.get("label")
    ]
    epoch_set = extract_epochs(eeg, sampling_rate, candidates, config=config, channels=channels)
    if epoch_set.epochs.size == 0:
        return {"epochs": 0}
    erps = compute_erps(epoch_set, sampling_rate)
    return {
        "epochs": int(epoch_set.epochs.shape[0]),
        "rejection_rate": epoch_set.rejection_rate,
        "event_types": sorted(set(epoch_set.labels)),
        "summary": summarize_erps(erps),
        "erps": erps,
        "times": epoch_set.times,
    }


def process_recording(session_json: str | Path, config: PipelineConfig | None = None) -> dict:
    """Run the full local pipeline over one exported session."""
    config = config or PipelineConfig()
    session = load_session(session_json)
    eeg = session["_eeg"]
    sampling_rate = int(session.get("sampling_rate", 128))
    channels = list(session.get("channels", CHANNELS))
    events = list(session.get("events", []))
    annotations = AnnotationStore.for_session(session["_path"])
    if len(annotations):
        events = events + annotations.to_events()
    metrics_rows = list(session.get("metrics", []))

    result: dict = {
        "session": str(session["_path"]),
        "participant": session.get("participant", "anonymous"),
        "duration_seconds": round(eeg.shape[0] / sampling_rate, 2) if eeg.size else 0.0,
        "sampling_rate": sampling_rate,
        "channels": len(channels),
        "events": len(events),
        "annotations": len(annotations),
        "figures": {},
    }
    if eeg.size and config.artifacts:
        result["artifacts"] = scan_artifacts(eeg, sampling_rate, config.window_seconds)
    if eeg.size and config.spectral:
        result["spectral"] = spectral_summary(eeg, sampling_rate)
        if eeg.shape[0] >= sampling_rate * 4:
            from open_emotiv.core.spectral import (
                compute_coherence,
                compute_psds,
                render_coherence_png,
                render_psd_png,
            )

            psd = compute_psds(eeg.T, sampling_rate, channels)
            result["spectral"]["alpha_peaks"] = {
                ch: round(freq, 2) for ch, freq in psd.alpha_peaks.items()
            }
            result["spectral"]["alpha_peak_global"] = round(psd.alpha_peak_global, 2)
            psd_png = render_psd_png(psd)
            if psd_png:
                result["figures"]["psd"] = psd_png
            coherence = compute_coherence(eeg.T, sampling_rate, channels, band="alpha")
            coherence_png = render_coherence_png(coherence)
            if coherence_png:
                result["figures"]["coherence"] = coherence_png
    if eeg.size and config.erp and events:
        erp = erp_analysis(eeg, sampling_rate, events, config.epoch_config, channels)
        result["erp"] = {key: value for key, value in erp.items() if key not in {"erps", "times"}}
        if erp.get("erps"):
            png = render_erp_png(erp["erps"], erp["times"], channels)
            if png:
                result["figures"]["erp"] = png
    if metrics_rows and config.insights:
        result["insights"] = generate_session_insights(
            metrics_rows, events, session.get("task", {})
        )
        review_png = render_review_png(metrics_rows, events)
        if review_png:
            result["figures"]["review"] = review_png
    if metrics_rows and any(event.get("type") == "stimulus_started" for event in events):
        responses = stimulus_responses(metrics_rows, events)
        result["responses"] = {
            "per_label": responses["per_label"],
            "per_variant": responses["per_variant"],
            "summary_rows": response_summary_rows(responses),
            "windows": responses["windows"],
        }
        comparison = compare_variants(responses)
        if comparison:
            result["comparison"] = comparison
            compare_png = render_comparison_png(comparison)
            if compare_png:
                result["figures"]["comparison"] = compare_png
    return result


def process_directory(root: str | Path, config: PipelineConfig | None = None) -> list[dict]:
    """Batch-process every session export in a folder tree."""
    root = Path(root)
    sessions = sorted(
        path
        for path in root.rglob("neurofeedback-experiment-*.json")
        if not path.name.endswith("-annotations.json")
    )
    return [process_recording(path, config) for path in sessions]
