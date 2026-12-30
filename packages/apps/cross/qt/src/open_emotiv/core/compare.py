"""A/B comparison across stimulus variants and whole sessions.

Emotiv Studio's comparative promise — "compare experiences across different
designs or assets" — implemented as honest local statistics: per-group mean
responses with spread, and pairwise Cohen's d effect sizes against a control
group. No opaque cloud scoring; every number traces to exported metric rows.
"""

from __future__ import annotations

import io

import numpy as np

from open_emotiv.core.stats import cohens_d


def compare_variants(
    responses: dict,
    metric: str = "attention",
    control: str | None = None,
) -> list[dict]:
    """Compare per-variant stimulus responses for one metric.

    `responses` is the output of `stimulus_responses`. The control group is
    the reference for effect sizes; without an explicit control the first
    sorted variant plays that role (reported in the row).
    """
    per_variant = responses.get("per_variant", {})
    per_stimulus = responses.get("per_stimulus", [])
    if not per_variant:
        return []
    # Collect per-presentation deltas for spread and effect sizes.
    deltas: dict[str, list[float]] = {variant: [] for variant in per_variant}
    for row in per_stimulus:
        variant = row.get("variant")
        if variant in deltas and row.get("complete", True):
            deltas[variant].append(float(row[metric]["delta"]))
    variants = sorted(per_variant)
    reference = control if control in per_variant else variants[0]
    rows = []
    for variant in variants:
        values = deltas.get(variant) or [0.0]
        summary = per_variant[variant]["metrics"].get(metric, {})
        row = {
            "variant": variant,
            "presentations": per_variant[variant]["presentations"],
            "mean_delta": summary.get("mean_delta", 0.0),
            "std_delta": round(float(np.std(values)), 2),
            "direction": summary.get("direction", "flat"),
            "is_control": variant == reference,
            "effect_vs_control": 0.0,
        }
        if variant != reference:
            reference_values = deltas.get(reference) or [0.0]
            row["effect_vs_control"] = round(cohens_d(values, reference_values), 2)
        rows.append(row)
    return rows


def compare_sessions(
    payloads: list[dict],
    metric: str = "attention",
) -> list[dict]:
    """Compare whole-session metric levels across exported sessions.

    Each payload is a session export dict (or a `load_session` result). Rows
    carry the participant, duration, mean metric, artifact load, and insight
    scores where present — the cross-session spreadsheet researchers build
    by hand today.
    """
    rows = []
    for payload in payloads:
        metrics = list(payload.get("metrics", []))
        values = [float(row.get(metric, 0.0)) for row in metrics if metric in row]
        insights = payload.get("insights", {}).get("performance_metrics", {})
        rows.append(
            {
                "session": str(payload.get("_path", payload.get("session", ""))),
                "participant": payload.get("participant", "anonymous"),
                "experiment": payload.get("experiment", {}).get("name", "")
                if isinstance(payload.get("experiment"), dict)
                else "",
                "duration": round(float(payload.get("elapsed_seconds", 0.0)), 1),
                "samples": len(values),
                "mean": round(float(np.mean(values)), 2) if values else 0.0,
                "std": round(float(np.std(values)), 2) if values else 0.0,
                "max": round(float(max(values)), 2) if values else 0.0,
                "insight": insights.get(metric),
            }
        )
    return rows


def compare_session_metric(
    payloads: list[dict],
    metric: str = "attention",
    control_index: int = 0,
) -> list[dict]:
    """Session comparison rows with pairwise effect sizes against a control."""
    rows = compare_sessions(payloads, metric)
    series = []
    for payload in payloads:
        metrics = list(payload.get("metrics", []))
        series.append([float(row.get(metric, 0.0)) for row in metrics if metric in row])
    control_values = series[control_index] if 0 <= control_index < len(series) else []
    for index, row in enumerate(rows):
        row["is_control"] = index == control_index
        row["effect_vs_control"] = (
            0.0 if index == control_index else round(cohens_d(series[index], control_values), 2)
        )
    return rows


def render_comparison_png(
    rows: list[dict],
    metric: str = "attention",
    dark: bool = True,
    width: float = 8.6,
    height: float = 4.6,
) -> bytes:
    """Grouped bar chart of per-variant or per-session responses."""
    if not rows:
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
    labels = [
        str(row.get("variant") or row.get("participant") or index + 1)
        for index, row in enumerate(rows)
    ]
    means = [float(row.get("mean_delta", row.get("mean", 0.0))) for row in rows]
    stds = [float(row.get("std_delta", row.get("std", 0.0))) for row in rows]
    effects = [row.get("effect_vs_control", 0.0) for row in rows]

    fig, axis = plt.subplots(figsize=(width, height))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.88, bottom=0.16)
    colors = ["#5AC8FA" if value >= 0 else "#ED8796" for value in means]
    bars = axis.bar(
        labels,
        means,
        yerr=stds,
        color=colors,
        alpha=0.85,
        capsize=4,
        error_kw={"lw": 1.0, "ecolor": pal["tick"]},
    )
    axis.axhline(0, color=pal["tick"], lw=0.8)
    for bar, effect, row in zip(bars, effects, rows, strict=False):
        note = "control" if row.get("is_control") else f"d = {effect:+.2f}"
        axis.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + (max(stds) if stds else 0.5) * 0.35,
            note,
            ha="center",
            va="bottom",
            fontsize=7,
            color=pal["label"],
        )
    has_deltas = any("mean_delta" in r for r in rows)
    ylabel = f"{metric} response (Δ vs pre-stimulus)" if has_deltas else f"mean {metric}"
    axis.set_ylabel(ylabel)
    axis.set_title("Variant comparison", loc="left", fontsize=10, color=pal["text"])
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110)
    plt.close(fig)
    return buffer.getvalue()
