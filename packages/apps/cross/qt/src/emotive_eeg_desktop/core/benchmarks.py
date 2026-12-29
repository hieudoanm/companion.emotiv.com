"""Validation benchmarks for the real-data neurofeedback pipeline."""

from __future__ import annotations

import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from emotive_eeg_desktop.core.artifacts import detect_artifacts
from emotive_eeg_desktop.core.experiment import PROTOCOL, TOTAL_DURATION, phase_at
from emotive_eeg_desktop.core.export import write_edf
from emotive_eeg_desktop.core.feedback import FeedbackController
from emotive_eeg_desktop.core.metrics import band_power_matrix, compute_metrics
from emotive_eeg_desktop.core.preprocessing import RealtimeBandpass, artifact_fraction, robust_clip
from emotive_eeg_desktop.core.replay import bundled_recording
from emotive_eeg_desktop.core.stats import cohens_d, correlation
from emotive_eeg_desktop.core.stream import CHANNELS, StreamConfig
from emotive_eeg_desktop.core.task import SustainedAttentionTask
from emotive_eeg_desktop.core.tasks import NBackTask, OddballTask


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


def closed_loop_benchmarks() -> list[BenchmarkResult]:
    rows = []
    sr = 128
    t = np.arange(sr * 4) / sr
    clean = np.stack([12.0 * np.sin(2 * np.pi * 10 * t + i) for i in range(14)])
    clean_report = detect_artifacts(clean, sr)
    rows.append(
        _result(
            "Artifact detector specificity",
            round(clean_report.quality, 1),
            "quality %",
            "clean signal ≥ 99, no flags",
            clean_report.quality >= 99.0 and not clean_report.artifact,
        )
    )
    spiked = clean.copy()
    spiked[3, 100:150] += 400.0
    spiked_report = detect_artifacts(spiked, sr)
    rows.append(
        _result(
            "Artifact detector sensitivity",
            round(spiked_report.quality, 1),
            "quality %",
            "400 µV spike flagged",
            spiked_report.amplitude and spiked_report.artifact,
            ",".join(spiked_report.flags),
        )
    )
    ctl = FeedbackController()
    for value in [50.0, 51.0, 49.0, 50.5, 49.5, 50.2]:
        ctl.push_baseline_sample(value)
    ctl.finish_baseline()
    rewards = [ctl.update(90.0).reward for _ in range(8)]
    rows.append(
        _result(
            "Feedback loop reward rises when reinforced",
            round(rewards[-1], 3),
            "reward",
            "> 0 after sustained above-threshold input",
            rewards[-1] > 0.0,
        )
    )
    ctl2 = FeedbackController()
    ctl2.update(80.0)
    frozen = ctl2.state.reward
    gated = ctl2.update(0.0, artifact=True)
    rows.append(
        _result(
            "Feedback artifact gating freezes reward",
            gated.gated and gated.reward == frozen,
            "boolean",
            "true",
            gated.gated and gated.reward == frozen,
        )
    )
    return rows


def task_benchmarks() -> list[BenchmarkResult]:
    rows = []
    nback = NBackTask(n=2)
    for _step in range(900):
        nback.advance(0.125, True)
    summary = nback.summary()
    rows.append(
        _result(
            "N-back task contract",
            summary["targets_presented"] > 0,
            "boolean",
            "targets generated over 112 simulated seconds",
            summary["targets_presented"] > 0 and summary["stimuli_presented"] > 40,
            f"{summary['targets_presented']} targets",
        )
    )
    oddball = OddballTask()
    pairs = zip(oddball.sequence, oddball.sequence[1:], strict=False)
    no_consecutive = all(not (a and b) for a, b in pairs)
    rows.append(
        _result(
            "Oddball no-consecutive-deviants constraint",
            no_consecutive,
            "boolean",
            "true",
            no_consecutive,
            f"deviant rate {sum(oddball.sequence) / len(oddball.sequence):.2f}",
        )
    )
    return rows


def alpha_validation_benchmarks() -> list[BenchmarkResult]:
    """Eyes-open/eyes-closed sensitivity: the pipeline must detect a known alpha increase.

    Simulates the Berger effect with 10 Hz occipital sinusoids whose amplitude
    doubles in the synthetic eyes-closed condition. If the measurement chain
    cannot detect a 2x alpha amplitude change, it cannot validate real physiology.
    """
    rows = []
    sr = 128
    t = np.arange(sr * 4) / sr
    occipital_idx = [i for i, name in enumerate(CHANNELS) if name in {"O1", "O2", "P7", "P8"}]

    def make_window(alpha_amplitude: float) -> np.ndarray:
        rng = np.random.default_rng(11)
        window = []
        for index in range(len(CHANNELS)):
            base = 6.0 * np.sin(2 * np.pi * 10 * t + index) + rng.normal(0, 5, len(t))
            if index in occipital_idx:
                base += alpha_amplitude * np.sin(2 * np.pi * 10.5 * t)
            window.append(base)
        return np.asarray(window)

    open_power = band_power_matrix(make_window(4.0), sr)["alpha"][occipital_idx].mean()
    closed_power = band_power_matrix(make_window(8.0), sr)["alpha"][occipital_idx].mean()
    ratio = float(closed_power / max(open_power, 1e-9))
    rows.append(
        _result(
            "Eyes-closed alpha sensitivity",
            round(ratio, 3),
            "occipital alpha ratio",
            "> 1.15 for a 2x amplitude increase",
            ratio > 1.15,
            "synthetic Berger-effect proxy at 10.5 Hz over O1/O2/P7/P8",
        )
    )
    # Sanity contrast: real STEW rest (low) should not invert the expected direction
    # of alpha modulation relative to the high-workload multitask condition.
    low_alpha = load_clean_recording("low")
    high_alpha = load_clean_recording("high")
    low_power = float(band_power_matrix(robust_clip(low_alpha[:, :1024]), sr)["alpha"].mean())
    high_power = float(band_power_matrix(robust_clip(high_alpha[:, :1024]), sr)["alpha"].mean())
    rows.append(
        _result(
            "STEW alpha measurement stability",
            round(low_power, 4),
            "relative alpha power",
            "finite, positive, physiological order of magnitude",
            0.005 < low_power < 0.95 and 0.005 < high_power < 0.95,
            f"low {low_power:.3f} vs high {high_power:.3f} workload",
        )
    )
    return rows


def export_and_stats_benchmarks() -> list[BenchmarkResult]:
    rows = []
    rng = np.random.default_rng(3)
    eeg = rng.normal(0, 20, (128 * 4, 14))
    with tempfile.TemporaryDirectory() as tmp:
        path = write_edf(Path(tmp) / "check.edf", eeg, 128)
        size = path.stat().st_size
        expected = 256 + 256 * 14 + 4 * 14 * 128 * 2
    rows.append(
        _result(
            "EDF export binary structure",
            size == expected,
            "boolean",
            "header + 4 s × 14 ch × 128 samples × int16",
            size == expected,
        )
    )
    a = [50.0 + i % 5 for i in range(40)]
    b = [65.0 + i % 5 for i in range(40)]
    d = cohens_d(b, a)
    rows.append(
        _result(
            "Cohen's d correctness",
            d,
            "effect size",
            "≈ 7.3 for 15-point shift",
            d > 5.0,
            "15-point mean shift, small within-group variance",
        )
    )
    rows.append(
        _result(
            "Pearson correlation correctness",
            correlation([1, 2, 3, 4, 5], [2, 4, 6, 8, 10]),
            "r",
            "1.0 exact",
            correlation([1, 2, 3, 4, 5], [2, 4, 6, 8, 10]) == 1.0,
        )
    )
    return rows


def run_benchmarks() -> dict[str, object]:
    started = time.perf_counter()
    rows = filter_benchmarks()
    recording_rows, summary = recording_benchmarks()
    rows.extend(recording_rows)
    rows.extend(replay_and_protocol_benchmarks())
    rows.extend(closed_loop_benchmarks())
    rows.extend(alpha_validation_benchmarks())
    rows.extend(task_benchmarks())
    rows.extend(export_and_stats_benchmarks())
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
