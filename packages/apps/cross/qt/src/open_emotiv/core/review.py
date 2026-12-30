"""Post-session review: per-phase analysis and matplotlib review rendering."""

from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from open_emotiv.core.stats import session_statistics

PHASE_COLORS = {
    "baseline": "#7C8DB0",
    "feedback_1": "#5AC8FA",
    "rest": "#9E9E9E",
    "feedback_2": "#B794F6",
    "transfer": "#34D399",
}


def compute_review(metric_rows: list[dict], events: list[dict], task_summary: dict) -> dict:
    """Structured review data for the Analysis page and exports."""
    stats = session_statistics(metric_rows, events)
    responses = [e for e in events if e.get("type") == "response"]
    misses = [e for e in events if e.get("type") == "stimulus_missed"]
    per_phase_performance: dict[str, dict] = {}
    for event in responses + misses:
        phase = str(event.get("phase", ""))
        if not phase:
            # Response events carry time but not phase; assign later if needed.
            continue
        row = per_phase_performance.setdefault(
            phase, {"hits": 0, "misses": 0, "false_alarms": 0, "rt": []}
        )
        if event.get("outcome") == "hit":
            row["hits"] += 1
            row["rt"].append(float(event.get("reaction_ms", 0.0)))
        elif event.get("outcome") == "false_alarm":
            row["false_alarms"] += 1
        elif event.get("type") == "stimulus_missed":
            row["misses"] += 1
    performance = {}
    for phase, row in per_phase_performance.items():
        performance[phase] = {
            "hits": row["hits"],
            "misses": row["misses"],
            "false_alarms": row["false_alarms"],
            "mean_reaction_ms": round(float(np.mean(row["rt"])), 1) if row["rt"] else 0.0,
        }
    return {
        "statistics": stats,
        "task_performance": performance,
        "task_summary": task_summary,
    }


REVIEW_COLORS = {
    True: {
        "figure": "#0B0D12",
        "axes": "#10131B",
        "edge": "#2A2F3D",
        "label": "#A5ADCB",
        "text": "#CAD3F5",
        "tick": "#7C8DB0",
    },
    False: {
        "figure": "#FFFFFF",
        "axes": "#F8F9FC",
        "edge": "#DDE1E9",
        "label": "#4B5261",
        "text": "#12151C",
        "tick": "#8A92A2",
    },
}


def render_review_png(
    metric_rows: list[dict],
    events: list[dict],
    width: float = 10.6,
    height: float = 6.2,
    dark: bool = True,
) -> bytes:
    """Render a publication-style session review figure as PNG bytes."""
    if not metric_rows:
        return b""
    times = np.array([float(r["time"]) for r in metric_rows])
    phases = [str(r["phase"]) for r in metric_rows]
    attention = np.array([float(r["attention"]) for r in metric_rows])
    flow = np.array([float(r["flow"]) for r in metric_rows])
    quality = np.array([float(r.get("signal_quality", 100.0)) for r in metric_rows])
    alpha = np.array([float(r.get("power_alpha", 0.0)) for r in metric_rows])
    beta = np.array([float(r.get("power_beta", 0.0)) for r in metric_rows])
    theta = np.array([float(r.get("power_theta", 0.0)) for r in metric_rows])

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
    fig, axes = plt.subplots(3, 1, figsize=(width, height), sharex=True)
    fig.subplots_adjust(hspace=0.32, left=0.06, right=0.98, top=0.93, bottom=0.08)

    def shade_phases(ax):
        start = times[0]
        for i in range(1, len(times)):
            if phases[i] != phases[i - 1] or i == len(times) - 1:
                color = PHASE_COLORS.get(phases[i - 1], "#444")
                ax.axvspan(start, times[i - 1], color=color, alpha=0.10, lw=0)
                ax.text(
                    (start + times[i - 1]) / 2,
                    1.02,
                    phases[i - 1].replace("_", " "),
                    transform=ax.get_xaxis_transform(),
                    ha="center",
                    va="bottom",
                    fontsize=7,
                    color=pal["label"],
                )
                start = times[i - 1]

    ax = axes[0]
    ax.plot(times, attention, color="#5AC8FA", lw=1.2, label="attention")
    ax.plot(times, flow, color="#B794F6", lw=1.2, label="flow")
    ax.set_ylim(0, 100)
    ax.set_ylabel("index")
    ax.legend(loc="lower right", fontsize=7, frameon=False, ncol=2)
    ax.set_title("Neurofeedback session review", loc="left", fontsize=10, color=pal["text"])
    shade_phases(ax)

    ax = axes[1]
    ax.plot(times, 100 * alpha, color="#34D399", lw=1.1, label="alpha")
    ax.plot(times, 100 * beta, color="#F5A97F", lw=1.1, label="beta")
    ax.plot(times, 100 * theta, color="#ED8796", lw=1.1, label="theta")
    ax.set_ylabel("relative power %")
    ax.legend(loc="upper right", fontsize=7, frameon=False, ncol=3)
    shade_phases(ax)

    ax = axes[2]
    ax.plot(times, quality, color="#7C8DB0", lw=1.1)
    ax.set_ylim(0, 105)
    ax.set_ylabel("quality %")
    ax.set_xlabel("session time (s)")
    responses = [e for e in events if e.get("type") == "response" and e.get("outcome") == "hit"]
    misses = [e for e in events if e.get("type") == "stimulus_missed"]
    if responses:
        ax.scatter(
            [float(e["time"]) for e in responses],
            [8] * len(responses),
            marker="^",
            s=14,
            color="#5AC8FA",
            label="hits",
        )
    if misses:
        ax.scatter(
            [float(e["time"]) for e in misses],
            [8] * len(misses),
            marker="v",
            s=14,
            color="#ED8796",
            label="misses",
        )
    if responses or misses:
        ax.legend(loc="lower right", fontsize=7, frameon=False, ncol=2)
    shade_phases(ax)

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110)
    plt.close(fig)
    return buffer.getvalue()
