"""Variant and session comparison contracts."""

from __future__ import annotations

from open_emotiv.core.compare import (
    compare_session_metric,
    compare_sessions,
    compare_variants,
    render_comparison_png,
)
from open_emotiv.core.response import stimulus_responses


def make_responses():
    rows = []
    events = []
    for trial in range(12):
        variant = "A" if trial % 2 == 0 else "B"
        onset = 5.0 + trial * 10.0
        events.append(
            {
                "time": onset,
                "type": "stimulus_started",
                "stimulus": f"ad{trial}",
                "label": "hero",
                "variant": variant,
            }
        )
    for tick in range(1300):
        t = tick * 0.1
        attention = 50.0
        for trial in range(12):
            onset = 5.0 + trial * 10.0
            if onset <= t < onset + 5.0:
                # Per-trial jitter keeps group variance realistic for effect sizes.
                jitter = (trial % 3) * 1.5
                attention = 50.0 + (18.0 if trial % 2 == 0 else 4.0) + jitter
        rows.append(
            {
                "time": round(t, 3),
                "attention": attention,
                "flow": 40.0,
                "cognitive_load": 30.0,
                "relaxation": 20.0,
            }
        )
    return stimulus_responses(rows, events)


def test_compare_variants_ranks_and_effects():
    rows = compare_variants(make_responses(), "attention", control="B")
    by_variant = {row["variant"]: row for row in rows}
    assert by_variant["A"]["mean_delta"] > by_variant["B"]["mean_delta"]
    assert by_variant["B"]["is_control"]
    assert not by_variant["A"]["is_control"]
    # A rises strongly over B — large positive effect size.
    assert by_variant["A"]["effect_vs_control"] > 1.0
    assert by_variant["A"]["direction"] == "rises"


def test_compare_variants_defaults_first_variant_as_control():
    rows = compare_variants(make_responses(), "attention")
    controls = [row for row in rows if row["is_control"]]
    assert len(controls) == 1
    assert controls[0]["variant"] == "A"


def test_compare_variants_empty_safe():
    assert compare_variants({"per_variant": {}, "per_stimulus": []}) == []


def make_payload(name, level, participant="P-1"):
    return {
        "participant": participant,
        "elapsed_seconds": 10.0,
        "experiment": {"name": name},
        "metrics": [
            {"time": t * 0.5, "attention": level + (t % 3), "flow": 40.0}
            for t in range(20)
        ],
        "insights": {"performance_metrics": {"attention": level}},
    }


def test_compare_sessions_rows():
    payloads = [make_payload("design-a", 70), make_payload("design-b", 50, "P-2")]
    rows = compare_sessions(payloads, "attention")
    assert len(rows) == 2
    assert rows[0]["mean"] > rows[1]["mean"]
    assert rows[0]["experiment"] == "design-a"
    assert rows[1]["participant"] == "P-2"
    assert rows[0]["insight"] == 70


def test_compare_session_metric_effect_sizes():
    payloads = [make_payload("control", 50), make_payload("strong", 75)]
    rows = compare_session_metric(payloads, "attention", control_index=0)
    assert rows[0]["is_control"]
    assert rows[0]["effect_vs_control"] == 0.0
    assert rows[1]["effect_vs_control"] > 1.0  # huge separation


def test_render_comparison_png_nonempty():
    rows = compare_variants(make_responses(), "attention", control="B")
    png = render_comparison_png(rows, "attention")
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_comparison_png([], "attention") == b""
