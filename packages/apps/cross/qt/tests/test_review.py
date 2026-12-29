"""Session review computation tests."""

from emotive_eeg_desktop.core.review import compute_review, render_review_png


def rows_and_events():
    rows = []
    events = []
    phases = [("baseline", 40), ("feedback_1", 40)]
    t = 0.0
    for phase, count in phases:
        for _ in range(count):
            rows.append(
                {
                    "time": t,
                    "phase": phase,
                    "attention": 55.0,
                    "flow": 60.0,
                    "cognitive_load": 40.0,
                    "relaxation": 50.0,
                    "signal_quality": 92.0,
                    "power_alpha": 0.3,
                    "power_beta": 0.2,
                    "power_theta": 0.2,
                }
            )
            t += 0.5
    events.append(
        {
            "type": "response",
            "outcome": "hit",
            "reaction_ms": 450,
            "time": 25.0,
            "phase": "feedback_1",
        }
    )
    events.append(
        {
            "type": "response",
            "outcome": "hit",
            "reaction_ms": 470,
            "time": 27.0,
            "phase": "feedback_1",
        }
    )
    events.append(
        {
            "type": "response",
            "outcome": "hit",
            "reaction_ms": 430,
            "time": 29.0,
            "phase": "feedback_1",
        }
    )
    events.append({"type": "stimulus_missed", "time": 31.0, "phase": "feedback_1"})
    return rows, events


def test_compute_review_structure():
    rows, events = rows_and_events()
    review = compute_review(rows, events, {"hits": 3})
    assert "baseline" in review["statistics"]["phases"]
    perf = review["task_performance"]["feedback_1"]
    assert perf["hits"] == 3
    assert perf["misses"] == 1
    assert 430 <= perf["mean_reaction_ms"] <= 470


def test_render_review_png_bytes():
    rows, events = rows_and_events()
    png = render_review_png(rows, events)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 5000


def test_render_empty_returns_empty():
    assert render_review_png([], []) == b""
