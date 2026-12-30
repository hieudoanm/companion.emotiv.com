"""Per-stimulus EEG response profiles — what captured or lost attention.

Emotiv Studio's core promise is identifying which moments of a creative asset
move people. For every time-locked stimulus event this module measures the
metric state before onset against the response after onset: mean shift, peak
change, and time-to-peak, per stimulus and aggregated per label and variant.
"""

from __future__ import annotations

import numpy as np

RESPONSE_METRICS = ("attention", "flow", "cognitive_load", "relaxation")


def stimulus_responses(
    metric_rows: list[dict],
    events: list[dict],
    pre_window: float = 2.0,
    post_window: float = 5.0,
    metrics: tuple[str, ...] = RESPONSE_METRICS,
) -> dict:
    """Measure EEG metric responses locked to each stimulus onset.

    `metric_rows` are the session's per-chunk rows (time + metric columns).
    Responses need at least one sample in both windows; stimuli too close to
    the recording start or end are reported with partial coverage flags so
    researchers can judge edge effects instead of silently dropping data.
    """
    if not metric_rows:
        return {"per_stimulus": [], "per_label": {}, "per_variant": {}}
    times = np.array([float(row["time"]) for row in metric_rows])
    series = {
        metric: np.array([float(row.get(metric, 0.0)) for row in metric_rows]) for metric in metrics
    }

    per_stimulus: list[dict] = []
    for event in events:
        if event.get("type") != "stimulus_started":
            continue
        onset = float(event.get("time", event.get("task_time", 0.0)))
        pre_mask = (times >= onset - pre_window) & (times < onset)
        post_mask = (times >= onset) & (times <= onset + post_window)
        row: dict = {
            "stimulus": event.get("stimulus", ""),
            "label": event.get("label") or event.get("value") or event.get("stimulus", ""),
            "variant": event.get("variant", ""),
            "onset": round(onset, 3),
            "kind": event.get("kind", ""),
            "pre_samples": int(pre_mask.sum()),
            "post_samples": int(post_mask.sum()),
            "complete": bool(pre_mask.any() and post_mask.sum() >= 3),
        }
        for metric in metrics:
            pre = series[metric][pre_mask]
            post = series[metric][post_mask]
            if pre.size and post.size:
                delta = float(post.mean() - pre.mean())
                peak_index = int(np.argmax(np.abs(post - pre.mean())))
                row[metric] = {
                    "pre": round(float(pre.mean()), 2),
                    "post": round(float(post.mean()), 2),
                    "delta": round(delta, 2),
                    "peak": round(float(post[peak_index] - pre.mean()), 2),
                    "peak_time": round(float(times[post_mask][peak_index] - onset), 3),
                }
            else:
                row[metric] = {"pre": 0.0, "post": 0.0, "delta": 0.0, "peak": 0.0, "peak_time": 0.0}
        per_stimulus.append(row)

    def aggregate(key: str) -> dict[str, dict]:
        groups: dict[str, list[dict]] = {}
        for row in per_stimulus:
            group_key = row.get(key) or row["label"]
            if group_key:
                groups.setdefault(group_key, []).append(row)
        out: dict[str, dict] = {}
        for group_key, rows in sorted(groups.items()):
            complete = [r for r in rows if r["complete"]] or rows
            summary: dict = {"presentations": len(rows), "metrics": {}}
            for metric in metrics:
                deltas = [r[metric]["delta"] for r in complete]
                peaks = [r[metric]["peak"] for r in complete]
                summary["metrics"][metric] = {
                    "mean_delta": round(float(np.mean(deltas)), 2),
                    "std_delta": round(float(np.std(deltas)), 2),
                    "mean_peak": round(float(np.mean(peaks)), 2),
                    "direction": (
                        "rises"
                        if np.mean(deltas) > 1.0
                        else "falls"
                        if np.mean(deltas) < -1.0
                        else "flat"
                    ),
                }
            out[group_key] = summary
        return out

    return {
        "per_stimulus": per_stimulus,
        "per_label": aggregate("label"),
        "per_variant": aggregate("variant"),
        "windows": {"pre": pre_window, "post": post_window},
    }


def response_summary_rows(responses: dict, metric: str = "attention") -> list[dict]:
    """Flat per-label rows sorted by response strength — the 'what moved people' table."""
    rows = []
    for label, summary in responses.get("per_label", {}).items():
        stats = summary["metrics"].get(metric)
        if not stats:
            continue
        rows.append(
            {
                "label": label,
                "presentations": summary["presentations"],
                "mean_delta": stats["mean_delta"],
                "mean_peak": stats["mean_peak"],
                "direction": stats["direction"],
            }
        )
    rows.sort(key=lambda row: abs(row["mean_delta"]), reverse=True)
    return rows
