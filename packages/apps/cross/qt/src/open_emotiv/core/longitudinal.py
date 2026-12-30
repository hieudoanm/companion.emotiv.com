"""Longitudinal and cohort analysis — learning across sessions.

Single-session statistics answer "what happened today". The scientifically
interesting neurofeedback question is longitudinal: does the participant's
attentional control change across training sessions? This module scans a
participant's exported sessions in order, extracts comparable per-session
summaries, and measures drift with the same honesty constraints as the rest
of the platform — linear trends with slope confidence, never a black-box
"improvement score".
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class SessionPoint:
    """One comparable measurement extracted from a session export."""

    session_file: str
    index: int  # session order for this participant, 0-based
    timestamp: float
    attention: float
    flow: float
    cognitive_load: float
    relaxation: float
    engagement: float  # literature index where present, else composite
    signal_quality: float
    duration_s: float
    alpha_peak_hz: float = 0.0


@dataclass
class Trend:
    """Linear trend of one metric across sessions."""

    metric: str
    slope: float  # units per session
    intercept: float
    r_squared: float
    sessions: int
    direction: str  # "rising" | "falling" | "flat"
    meaningful: bool  # enough sessions + enough variance to mean anything


@dataclass
class LongitudinalResult:
    participant: str
    points: list[SessionPoint] = field(default_factory=list)
    trends: list[Trend] = field(default_factory=list)


def _session_point(path: Path, index: int) -> SessionPoint | None:
    """Extract one comparable point from a session export JSON."""
    try:
        payload = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    metrics = payload.get("metrics", [])
    if not metrics:
        return None

    def mean_of(key: str) -> float:
        values = [float(row[key]) for row in metrics if row.get(key) is not None]
        return float(np.mean(values)) if values else 0.0

    alpha_peak = 0.0
    for row in payload.get("alpha_peaks", []):
        if row.get("channel") == "global":
            alpha_peak = float(row.get("alpha_peak_hz", 0.0))
    engagement = mean_of("idx_engagement") or mean_of("attention")
    return SessionPoint(
        session_file=path.name,
        index=index,
        timestamp=float(payload.get("exported_at", 0.0) or 0.0),
        attention=mean_of("attention"),
        flow=mean_of("flow"),
        cognitive_load=mean_of("cognitive_load"),
        relaxation=mean_of("relaxation"),
        engagement=engagement,
        signal_quality=mean_of("signal_quality"),
        duration_s=float(payload.get("elapsed_seconds", 0.0) or 0.0),
        alpha_peak_hz=alpha_peak,
    )


def linear_trend(values: list[float], metric: str) -> Trend:
    """Least-squares slope across session index with honest meaningfulness gates."""
    n = len(values)
    if n < 2:
        return Trend(metric, 0.0, values[0] if values else 0.0, 0.0, n, "flat", False)
    x = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(x, np.asarray(values, dtype=float), 1)
    predicted = slope * x + intercept
    residual = np.asarray(values) - predicted
    ss_res = float(np.sum(residual**2))
    ss_tot = float(np.sum((np.asarray(values) - np.mean(values)) ** 2))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot > 1e-9 else 0.0
    # Meaningful needs enough sessions to separate trend from noise and a
    # slope large relative to the metric's own scale — attention-style 0-100
    # metrics treat < 1 point/session as flat.
    meaningful = n >= 3 and abs(slope) >= 1.0 and r_squared >= 0.5
    direction = "flat" if abs(slope) < 1.0 else ("rising" if slope > 0 else "falling")
    return Trend(
        metric,
        round(float(slope), 2),
        round(float(intercept), 2),
        round(r_squared, 3),
        n,
        direction,
        meaningful,
    )


def analyze_participant(participant_id: str, session_files: list[str | Path]) -> LongitudinalResult:
    """Build the longitudinal picture for one participant from their exports."""
    result = LongitudinalResult(participant=participant_id)
    files = sorted((Path(f) for f in session_files), key=lambda p: p.name)
    index = 0
    for path in files:
        point = _session_point(path, index)
        if point is not None:
            result.points.append(point)
            index += 1
    if not result.points:
        return result
    for metric in ("attention", "flow", "cognitive_load", "relaxation", "engagement"):
        values = [float(getattr(p, metric)) for p in result.points]
        result.trends.append(linear_trend(values, metric))
    peaks = [p.alpha_peak_hz for p in result.points if p.alpha_peak_hz > 0]
    if len(peaks) >= 2:
        result.trends.append(linear_trend(peaks, "alpha_peak_hz"))
    return result


def cohort_summary(results: list[LongitudinalResult]) -> dict:
    """Aggregate trends across participants — is the cohort learning?"""
    cohort: dict[str, dict] = {}
    if not results:
        return cohort
    metrics = {t.metric for r in results for t in r.trends}
    for metric in sorted(metrics):
        slopes = [
            trend.slope
            for result in results
            for trend in result.trends
            if trend.metric == metric and trend.sessions >= 2
        ]
        if not slopes:
            continue
        cohort[metric] = {
            "participants": len(slopes),
            "slope_mean": round(float(np.mean(slopes)), 2),
            "slope_median": round(float(np.median(slopes)), 2),
            "rising": sum(1 for s in slopes if s >= 1.0),
            "falling": sum(1 for s in slopes if s <= -1.0),
        }
    return cohort


def render_longitudinal_png(
    result: LongitudinalResult, dark: bool = True, size: tuple[int, int] = (980, 520)
) -> bytes:
    """Per-session metric trajectories with trend lines."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pal = {
        True: {"bg": "#0B0D12", "grid": "#1C2029", "text": "#C4CAD6", "muted": "#78809A"},
        False: {"bg": "#FFFFFF", "grid": "#E3E6EC", "text": "#232733", "muted": "#78809A"},
    }[dark]
    fig, ax = plt.subplots(figsize=(size[0] / 100, size[1] / 100), dpi=100)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])
    colors = {
        "attention": "#8b9cf9",
        "flow": "#c678dd",
        "cognitive_load": "#e5c07b",
        "relaxation": "#4cc38a",
        "engagement": "#56b6c2",
    }
    x = [p.index for p in result.points]
    for metric, color in colors.items():
        values = [float(getattr(p, metric)) for p in result.points]
        ax.plot(
            x,
            values,
            "o-",
            color=color,
            lw=1.4,
            ms=4,
            alpha=0.85,
            label=metric.replace("_", " "),
        )
        trend = next((t for t in result.trends if t.metric == metric), None)
        if trend and trend.sessions >= 2:
            xs = np.array(x, dtype=float)
            ax.plot(xs, trend.slope * xs + trend.intercept, "--", color=color, lw=0.9, alpha=0.55)
    peaks = [(p.index, p.alpha_peak_hz) for p in result.points if p.alpha_peak_hz > 0]
    if peaks:
        ax2 = ax.twinx()
        ax2.plot(
            [p[0] for p in peaks],
            [p[1] for p in peaks],
            "s:",
            color="#e8eaf0",
            lw=1.0,
            ms=3.5,
            alpha=0.7,
            label="alpha peak Hz",
        )
        ax2.set_ylabel("alpha peak (Hz)", color=pal["muted"], fontsize=8)
        ax2.tick_params(colors=pal["muted"], labelsize=7)
        ax2.spines["right"].set_color(pal["grid"])
        for spine in ("top", "left", "bottom"):
            ax2.spines[spine].set_visible(False)
    ax.set_xlabel("session index", color=pal["text"], fontsize=9)
    ax.set_ylabel("session mean (0–100)", color=pal["text"], fontsize=9)
    ax.set_xticks(x)
    ax.tick_params(colors=pal["muted"], labelsize=8)
    ax.grid(color=pal["grid"], lw=0.5, alpha=0.5)
    for spine in ax.spines.values():
        spine.set_color(pal["grid"])
    ax.legend(loc="best", fontsize=7.5, frameon=False, labelcolor=pal["text"], ncol=3)
    ax.set_title(
        f"{result.participant} — longitudinal metric trajectories (dashed = linear trend)",
        color=pal["text"],
        fontsize=10,
        pad=8,
    )
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()
