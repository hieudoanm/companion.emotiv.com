"""Validation benchmarks for the real-data neurofeedback pipeline."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import numpy as np

from emotive_eeg_desktop.core.experiment import PROTOCOL, TOTAL_DURATION, phase_at
from emotive_eeg_desktop.core.metrics import band_power_matrix, compute_metrics
from emotive_eeg_desktop.core.preprocessing import RealtimeBandpass, artifact_fraction, robust_clip
from emotive_eeg_desktop.core.replay import bundled_recording
from emotive_eeg_desktop.core.stream import CHANNELS, StreamConfig
from emotive_eeg_desktop.core.task import SustainedAttentionTask


@dataclass(frozen=True)
class BenchmarkResult:
    name: str
    value: float | int | str
    unit: str
    target: str
    passed: bool
    details: str = ""


def _result(name, value, unit, target, passed, details="") -> BenchmarkResult:
    return BenchmarkResult(name, value, unit, target, bool(passed), details)


def filter_benchmarks() -> list[BenchmarkResult]:
    sr = 128
    t = np.arange(1024) / sr
    rows = []
    for frequency, target_low, target_high, label in [
        (0.2, 0.0, 0.02, "sub-band attenuation"),
        (10.0, 0.95, 1.05, "alpha pass-band retention"),
    ]:
        x = np.tile(np.sin(2 * np.pi * frequency * t), (len(CHANNELS), 1)).T.astype(np.float32)
        filt = RealtimeBandpass(len(CHANNELS), sr)
        y = np.concatenate([filt.process(x[i : i + 16]) for i in range(0, len(x), 16)], axis=0).T
        ratio = float(np.sqrt(np.mean(y[0, 512:] ** 2)) / np.sqrt(np.mean(x[512:, 0] ** 2)))
        rows.append(
            _result(
                f"Filter {label}",
                round(ratio, 4),
                "amplitude ratio",
                f"{target_low}–{target_high}",
                target_low <= ratio <= target_high,
                f"{frequency} Hz test sinusoid",
            )
        )
    x = np.tile(np.sin(2 * np.pi * 10 * t), (len(CHANNELS), 1))
    alpha = float(band_power_matrix(x, sr)["alpha"].mean())
    rows.append(
        _result(
            "Spectral alpha recovery", round(alpha, 4), "relative power", "> 0.95", alpha > 0.95
        )
    )
    return rows


def load_clean_recording(condition: str) -> np.ndarray:
    recording = bundled_recording(f"stew_sub12_{condition}.npz")
    filt = RealtimeBandpass(len(CHANNELS), recording.config.sampling_rate)
    chunks = []
    for start in range(0, len(recording.data) - 128, 128):
        chunks.append(filt.process(recording.data[start : start + 128]))
    return np.concatenate(chunks, axis=0).T


def recording_benchmarks() -> tuple[list[BenchmarkResult], dict[str, dict[str, float]]]:
    rows = []
    metric_summary = {}
    for condition in ("low", "high"):
        recording = bundled_recording(f"stew_sub12_{condition}.npz")
        shape_ok = recording.data.shape == (19200, len(CHANNELS))
        finite = bool(np.isfinite(recording.data).all())
        rows.append(
            _result(
                f"STEW {condition} recording contract",
                "19200×14" if shape_ok else "×".join(map(str, recording.data.shape)),
                "shape",
                "19200×14 finite",
                shape_ok and finite,
                "150 seconds at 128 Hz",
            )
        )
        rows.append(
            _result(
                f"STEW {condition} artifact exposure",
                round(artifact_fraction(recording.data.T), 4),
                "fraction",
                "measured",
                True,
                "simple >150 µV any-channel criterion; not a rejection target",
            )
        )
        clean = load_clean_recording(condition)
        distributions = []
        cognitive = []
        attention = []
        for start in range(0, clean.shape[1] - 512, 256):
            window = robust_clip(clean[:, start : start + 512])
            distributions.append(
                {k: float(v.mean()) for k, v in band_power_matrix(window, 128).items()}
            )
            metrics = compute_metrics(window, 128)
            cognitive.append(metrics.cognitive_load)
            attention.append(metrics.attention)
        metric_summary[condition] = {
            "cognitive_load_mean": float(np.mean(cognitive)),
            "attention_mean": float(np.mean(attention)),
            **{
                f"{name}_mean": float(np.mean([row[name] for row in distributions]))
                for name in distributions[0]
            },
        }
    return rows, metric_summary


def replay_and_protocol_benchmarks() -> list[BenchmarkResult]:
    cfg = StreamConfig()
    recording = bundled_recording("stew_sub12_low.npz", cfg)
    first = recording.read()
    shape_ok = first.shape == (cfg.chunk_size, len(CHANNELS))
    recording.position = len(recording.data) - 4
    wrapped = recording.read()
    continuous = np.allclose(wrapped[:4], recording.data[-4:]) and np.allclose(
        wrapped[4:], recording.data[: cfg.chunk_size - 4]
    )
    rows = [
        _result(
            "Replay chunk contract",
            first.shape,
            "samples×channels",
            f"{cfg.chunk_size}×14",
            shape_ok,
        ),
        _result("Replay circular continuity", continuous, "boolean", "true", continuous),
    ]
    expected = ["baseline", "feedback_1", "rest", "feedback_2", "transfer"]
    actual = []
    for phase in PROTOCOL:
        midpoint = sum(p.duration for p in PROTOCOL[: PROTOCOL.index(phase)]) + phase.duration / 2
        actual.append(phase_at(midpoint)[1].key)
    rows.append(
        _result(
            "Experiment phase machine",
            ",".join(actual),
            "phase order",
            ",".join(expected),
            actual == expected,
            f"total duration {TOTAL_DURATION:.0f} s",
        )
    )
    task = SustainedAttentionTask()
    events = []
    for _step in range(1200):
        events.extend(task.advance(0.125, True))
    summary = task.summary()
    rows.extend(
        [
            _result(
                "Continuous-performance target rate",
                summary["target_rate"],
                "fraction",
                "0.15–0.30",
                0.15 <= summary["target_rate"] <= 0.30,
                f"{summary['stimuli_presented']} stimuli over 150 simulated seconds",
            ),
            _result(
                "Continuous-performance miss accounting",
                summary["misses"] == summary["targets_presented"],
                "boolean",
                "true without responses",
                summary["misses"] == summary["targets_presented"],
                f"{summary['misses']} misses / {summary['targets_presented']} targets",
            ),
        ]
    )
    return rows


def run_benchmarks() -> dict[str, object]:
    started = time.perf_counter()
    rows = filter_benchmarks()
    recording_rows, summary = recording_benchmarks()
    rows.extend(recording_rows)
    rows.extend(replay_and_protocol_benchmarks())
    load_difference = summary["high"]["cognitive_load_mean"] - summary["low"]["cognitive_load_mean"]
    attention_difference = summary["low"]["attention_mean"] - summary["high"]["attention_mean"]
    rows.extend(
        [
            _result(
                "STEW workload cognitive-load contrast",
                round(load_difference, 2),
                "points",
                "> 10",
                load_difference > 10,
                "high-workload mean minus low-workload mean",
            ),
            _result(
                "STEW workload attention contrast",
                round(attention_difference, 2),
                "points",
                "> 10",
                attention_difference > 10,
                "low-workload mean minus high-workload mean",
            ),
        ]
    )
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_seconds": round(time.perf_counter() - started, 3),
        "passed": sum(row.passed for row in rows),
        "total": len(rows),
        "all_passed": all(row.passed for row in rows),
        "results": [asdict(row) for row in rows],
        "band_metric_summary": summary,
        "limitations": [
            "Prerecorded replay is not contingent neurofeedback.",
            "Artifact handling is intentionally simple and does not replace manual/ICA cleaning.",
            "Attention and flow indices are prototype composites, not validated clinical measures.",
        ],
    }
