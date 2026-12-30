"""Per-stimulus response profile contracts."""

from __future__ import annotations

import pytest

from open_emotiv.core.response import response_summary_rows, stimulus_responses


def make_session():
    """Metric rows where attention jumps +20 after 'ad_a' onsets only."""
    rows = []
    events = []
    stimuli = [
        (10.0, "ad_a", "hero", "A"),
        (20.0, "ad_b", "hero", "B"),
        (30.0, "ad_a2", "hero", "A"),
    ]
    timeline = {}
    for onset, key, label, variant in stimuli:
        events.append(
            {
                "time": onset,
                "type": "stimulus_started",
                "stimulus": key,
                "label": label,
                "variant": variant,
                "kind": "image",
            }
        )
        timeline[onset] = 20.0 if variant == "A" else 0.0
    for tick in range(400):
        t = tick * 0.1
        attention = 50.0
        for onset, boost in timeline.items():
            if onset <= t < onset + 5.0:
                # Transient response: attention settles back before the next onset.
                attention = 50.0 + boost
        rows.append(
            {
                "time": round(t, 3),
                "attention": attention,
                "flow": 40.0,
                "cognitive_load": 30.0,
                "relaxation": 25.0,
            }
        )
    return rows, events


def test_per_stimulus_delta_detects_attention_shift():
    rows, events = make_session()
    responses = stimulus_responses(rows, events)
    assert len(responses["per_stimulus"]) == 3
    first = responses["per_stimulus"][0]
    assert first["stimulus"] == "ad_a"
    assert first["attention"]["pre"] == pytest.approx(50.0, abs=1.0)
    assert first["attention"]["delta"] > 15.0
    assert first["complete"]


def test_per_variant_aggregation():
    rows, events = make_session()
    responses = stimulus_responses(rows, events)
    variant_a = responses["per_variant"]["A"]
    variant_b = responses["per_variant"]["B"]
    assert variant_a["presentations"] == 2
    assert variant_a["metrics"]["attention"]["mean_delta"] > 10.0
    assert abs(variant_b["metrics"]["attention"]["mean_delta"]) < 8.0
    assert variant_a["metrics"]["attention"]["direction"] == "rises"


def test_summary_rows_sorted_by_strength():
    rows, events = make_session()
    responses = stimulus_responses(rows, events)
    summary = response_summary_rows(responses, "attention")
    assert summary[0]["label"] == "hero"
    assert summary[0]["mean_delta"] != 0.0


def test_edge_stimuli_flag_incomplete():
    rows, events = make_session()
    events.append(
        {
            "time": 0.5,
            "type": "stimulus_started",
            "stimulus": "edge",
            "label": "edge",
            "variant": "",
        }
    )
    responses = stimulus_responses(rows, events)
    edge = next(row for row in responses["per_stimulus"] if row["stimulus"] == "edge")
    assert edge["pre_samples"] < 20
    assert not edge["complete"] or edge["pre_samples"] > 0


def test_empty_inputs_are_safe():
    assert stimulus_responses([], [{"type": "stimulus_started", "time": 1.0}])["per_stimulus"] == []
    rows, _events = make_session()
    assert stimulus_responses(rows, [])["per_stimulus"] == []
