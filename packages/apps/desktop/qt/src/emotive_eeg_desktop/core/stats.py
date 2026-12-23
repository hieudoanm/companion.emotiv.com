"""Statistical summaries for neurofeedback sessions."""

from __future__ import annotations

import numpy as np


def cohens_d(a: list[float], b: list[float]) -> float:
    """Pooled-standard-deviation effect size of a versus b."""
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if len(x) < 2 or len(y) < 2:
        return 0.0
    pooled = np.sqrt(
        ((len(x) - 1) * x.var(ddof=1) + (len(y) - 1) * y.var(ddof=1)) / (len(x) + len(y) - 2)
    )
    if pooled < 1e-12:
        return 0.0
    return round(float((x.mean() - y.mean()) / pooled), 3)


def phase_summaries(
    metric_rows: list[dict], metrics=("attention", "flow", "cognitive_load", "relaxation")
) -> dict:
    """Mean/median/sd of each metric per experiment phase."""
    phases: dict[str, list[dict]] = {}
    for row in metric_rows:
        phases.setdefault(str(row["phase"]), []).append(row)
    out = {}
    for phase, rows in phases.items():
        summary = {"samples": len(rows)}
        for metric in metrics:
            values = [float(r[metric]) for r in rows if metric in r]
            if values:
                arr = np.asarray(values)
                summary[metric] = {
                    "mean": round(float(arr.mean()), 2),
                    "median": round(float(np.median(arr)), 2),
                    "sd": round(float(arr.std()), 2),
                    "n": len(values),
                }
        quality = [float(r["signal_quality"]) for r in rows if "signal_quality" in r]
        if quality:
            summary["signal_quality"] = round(float(np.mean(quality)), 1)
        out[phase] = summary
    return out


def baseline_contrasts(summaries: dict, baseline_phase="baseline", metric="attention") -> dict:
    """Change scores of every phase against the baseline phase."""
    base = summaries.get(baseline_phase, {}).get(metric)
    if not base:
        return {}
    out = {}
    for phase, summary in summaries.items():
        if phase == baseline_phase or metric not in summary:
            continue
        mean_change = round(summary[metric]["mean"] - base["mean"], 2)
        out[phase] = {
            "mean_change": mean_change,
            "pct_change": round(100.0 * mean_change / max(abs(base["mean"]), 1e-9), 1),
        }
    return out


def phase_effect_sizes(
    metric_rows: list[dict], baseline_phase="baseline", metric="attention"
) -> dict:
    """Cohen's d of each phase's metric distribution versus baseline."""
    phases: dict[str, list[float]] = {}
    for row in metric_rows:
        if metric in row:
            phases.setdefault(str(row["phase"]), []).append(float(row[metric]))
    baseline = phases.get(baseline_phase, [])
    return {
        phase: cohens_d(values, baseline)
        for phase, values in phases.items()
        if phase != baseline_phase
    }


def correlation(x: list[float], y: list[float]) -> float:
    """Pearson correlation with degenerate-input protection."""
    a, b = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if len(a) < 3 or len(b) < 3 or len(a) != len(b):
        return 0.0
    if a.std() < 1e-12 or b.std() < 1e-12:
        return 0.0
    return round(float(np.corrcoef(a, b)[0, 1]), 3)


def behavior_physiology_correlations(metric_rows: list[dict], events: list[dict]) -> dict:
    """Correlate attention/load metrics with reaction times from response events."""
    responses = [e for e in events if e.get("type") == "response" and "reaction_ms" in e]
    hits = [e for e in responses if e.get("outcome") == "hit"]
    if len(hits) < 3 or not metric_rows:
        return {}
    times = np.array([float(r["time"]) for r in metric_rows])
    attention = np.array([float(r["attention"]) for r in metric_rows])
    load = np.array([float(r["cognitive_load"]) for r in metric_rows])
    rt, att, ld = [], [], []
    for hit in hits:
        idx = int(np.argmin(np.abs(times - float(hit["time"]))))
        rt.append(float(hit["reaction_ms"]))
        att.append(float(attention[idx]))
        ld.append(float(load[idx]))
    return {
        "attention_vs_reaction_ms": correlation(att, rt),
        "load_vs_reaction_ms": correlation(ld, rt),
        "hit_count": len(hits),
    }


def learning_slope(session_summaries: list[dict], metric="attention", phase="feedback_1") -> float:
    """Linear slope of a phase metric across repeated sessions."""
    values = []
    for summary in session_summaries:
        value = summary.get("phases", {}).get(phase, {}).get(metric, {}).get("mean")
        if value is not None:
            values.append(float(value))
    if len(values) < 2:
        return 0.0
    x = np.arange(len(values), dtype=float)
    slope = float(np.polyfit(x, np.asarray(values), 1)[0])
    return round(slope, 3)


def session_statistics(metric_rows: list[dict], events: list[dict]) -> dict:
    """Full statistical bundle embedded in session exports and the review screen."""
    summaries = phase_summaries(metric_rows)
    return {
        "phases": summaries,
        "attention_contrast": baseline_contrasts(summaries, metric="attention"),
        "attention_effect_sizes": phase_effect_sizes(metric_rows, metric="attention"),
        "behavior_physiology": behavior_physiology_correlations(metric_rows, events),
    }
