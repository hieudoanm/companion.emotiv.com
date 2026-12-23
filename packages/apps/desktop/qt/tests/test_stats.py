"""Statistical summary tests."""

from emotive_eeg_desktop.core.stats import (
    baseline_contrasts,
    cohens_d,
    correlation,
    learning_slope,
    phase_summaries,
    session_statistics,
)


def metric_rows():
    rows = []
    for i in range(40):
        rows.append(
            {
                "time": i * 0.5,
                "phase": "baseline",
                "attention": 50.0,
                "flow": 60.0,
                "cognitive_load": 40.0,
                "relaxation": 55.0,
                "signal_quality": 95.0,
            }
        )
    for i in range(40):
        rows.append(
            {
                "time": 20 + i * 0.5,
                "phase": "feedback_1",
                "attention": 65.0,
                "flow": 62.0,
                "cognitive_load": 42.0,
                "relaxation": 50.0,
                "signal_quality": 90.0,
            }
        )
    return rows


def test_phase_summaries_means():
    summaries = phase_summaries(metric_rows())
    assert summaries["baseline"]["attention"]["mean"] == 50.0
    assert summaries["feedback_1"]["attention"]["n"] == 40
    assert summaries["feedback_1"]["signal_quality"] == 90.0


def test_baseline_contrast_and_effect_size():
    summaries = phase_summaries(metric_rows())
    contrast = baseline_contrasts(summaries)
    assert contrast["feedback_1"]["mean_change"] == 15.0
    rows = metric_rows()
    for i, row in enumerate(rows):
        row["attention"] += (i % 5) - 2
    stats = session_statistics(rows, [])
    d = stats["attention_effect_sizes"]["feedback_1"]
    assert d > 1.0  # large positive shift


def test_cohens_d_degenerate():
    assert cohens_d([1, 1], [1, 1]) == 0.0
    assert cohens_d([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]) < 0


def test_correlation_values():
    assert correlation([1, 2, 3, 4], [1, 2, 3, 4]) == 1.0
    assert correlation([1, 2, 3, 4], [4, 3, 2, 1]) == -1.0
    assert correlation([1, 1, 1], [1, 2, 3]) == 0.0


def test_behavior_physiology_correlation():
    rows = metric_rows()
    events = [
        {"type": "response", "outcome": "hit", "reaction_ms": 500, "time": 20.5},
        {"type": "response", "outcome": "hit", "reaction_ms": 480, "time": 21.0},
        {"type": "response", "outcome": "hit", "reaction_ms": 510, "time": 22.0},
    ]
    stats = session_statistics(rows, events)
    assert stats["behavior_physiology"]["hit_count"] == 3


def test_learning_slope():
    sessions = [
        {"phases": {"feedback_1": {"attention": {"mean": 50.0}}}},
        {"phases": {"feedback_1": {"attention": {"mean": 55.0}}}},
        {"phases": {"feedback_1": {"attention": {"mean": 60.0}}}},
    ]
    assert learning_slope(sessions) == 5.0
    assert learning_slope(sessions[:1]) == 0.0
