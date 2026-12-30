"""Transparent, local insight generation for EEG sessions.

The EmotivIQ-inspired metrics here are explainable heuristics computed from the
same spectral rows that are exported. They are not validated clinical or
commercial performance metrics; the calculation and confidence are exported so
researchers can inspect exactly what was inferred.
"""

from __future__ import annotations

import numpy as np


def _mean(rows: list[dict], key: str) -> float:
    values = [float(row[key]) for row in rows if key in row]
    return float(np.mean(values)) if values else 0.0


def performance_metrics(metric_rows: list[dict]) -> dict[str, float]:
    """Compute Studio-style state summaries without opaque cloud processing."""
    if not metric_rows:
        return {}
    attention = _mean(metric_rows, "attention")
    load = _mean(metric_rows, "cognitive_load")
    relaxation = _mean(metric_rows, "relaxation")
    flow = _mean(metric_rows, "flow")
    beta = _mean(metric_rows, "power_beta")
    gamma = _mean(metric_rows, "power_gamma")
    alpha = _mean(metric_rows, "power_alpha")
    excitement = float(np.clip(100 * (0.72 * beta + 0.58 * gamma) / 0.42, 0, 100))
    interest = float(np.clip(0.58 * attention + 0.28 * flow + 0.14 * relaxation, 0, 100))
    metrics = {
        "attention": round(attention, 1),
        "interest": round(interest, 1),
        "excitement": round(excitement, 1),
        "stress": round(float(np.clip(load, 0, 100)), 1),
        "relaxation": round(float(np.clip(relaxation + 8 * alpha, 0, 100)), 1),
    }
    # When the literature-derived indices were recorded (idx_ columns), they
    # replace the composite engagement heuristic — a citable measurement is
    # strictly better than an ad-hoc one. Sessions exported before the indices
    # existed fall back transparently.
    if "idx_engagement" in metric_rows[0]:
        metrics["engagement"] = round(_mean(metric_rows, "idx_engagement"), 1)
    else:
        metrics["engagement"] = round(float(np.clip(0.72 * attention + 0.28 * flow, 0, 100)), 1)
    for key, column in (
        ("workload", "idx_workload"),
        ("fatigue", "idx_fatigue"),
        ("faa", "idx_faa"),
    ):
        value = _mean(metric_rows, column)
        if value or column in metric_rows[0]:
            metrics[key] = round(value, 1)
    return metrics


def generate_session_insights(
    metric_rows: list[dict], events: list[dict], task_summary: dict | None = None
) -> dict:
    """Build an auditable session summary with plain-language findings."""
    metrics = performance_metrics(metric_rows)
    if not metric_rows:
        return {
            "performance_metrics": {},
            "summary": [],
            "method": "No metric rows were recorded.",
            "confidence": "none",
        }

    quality = _mean(metric_rows, "signal_quality")
    artifact_windows = sum(bool(row.get("artifact")) for row in metric_rows)
    artifact_ratio = 100.0 * artifact_windows / len(metric_rows)
    phase_means: dict[str, list[float]] = {}
    for row in metric_rows:
        phase_means.setdefault(str(row.get("phase", "unknown")), []).append(float(row["attention"]))
    attention_by_phase = {
        phase: round(float(np.mean(values)), 1) for phase, values in phase_means.items()
    }
    baseline = attention_by_phase.get("baseline")
    best_phase = max(attention_by_phase, key=attention_by_phase.get)
    summary = [
        f"Mean attention was highest during {best_phase.replace('_', ' ')} "
        f"({attention_by_phase[best_phase]:.1f}/100)."
    ]
    if baseline is not None:
        contrasts = {
            phase: round(value - baseline, 1)
            for phase, value in attention_by_phase.items()
            if phase != "baseline"
        }
        if contrasts:
            strongest = max(contrasts, key=lambda key: abs(contrasts[key]))
            direction = "above" if contrasts[strongest] >= 0 else "below"
            summary.append(
                f"{strongest.replace('_', ' ').title()} attention was "
                f"{abs(contrasts[strongest]):.1f} points {direction} baseline."
            )
    summary.append(
        f"Mean signal quality was {quality:.1f}/100; artifacts affected {artifact_ratio:.1f}% "
        "of metric windows."
    )
    hits = sum(1 for event in events if event.get("outcome") == "hit")
    false_alarms = sum(1 for event in events if event.get("outcome") == "false_alarm")
    if hits or false_alarms:
        summary.append(
            f"Behavioral performance included {hits} hits and {false_alarms} false alarms."
        )
    elif task_summary:
        summary.append("A cognitive task was configured, but no scored responses were recorded.")
    if quality >= 80 and artifact_ratio < 15:
        confidence = "high"
    elif quality >= 60:
        confidence = "moderate"
    else:
        confidence = "low"
    return {
        "performance_metrics": metrics,
        "attention_by_phase": attention_by_phase,
        "quality": {
            "mean_signal_quality": round(quality, 1),
            "artifact_window_percent": round(artifact_ratio, 1),
        },
        "summary": summary,
        "method": (
            "Local explainable heuristics over exported spectral band-power and task events; "
            "not cloud inference, clinical inference, or Emotiv-validated performance metrics."
        ),
        "confidence": confidence,
    }
