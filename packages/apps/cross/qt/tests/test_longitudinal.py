"""Longitudinal analysis — cross-session trends and cohort aggregation."""

import json

import numpy as np
import pytest

from open_emotiv.core.longitudinal import (
    analyze_participant,
    cohort_summary,
    linear_trend,
    render_longitudinal_png,
)


def write_session(path, attention, flow=50.0, load=40.0, relax=30.0, alpha_peak=0.0, n=20):
    rows = [
        {
            "attention": attention + np.sin(i) * 2,
            "flow": flow,
            "cognitive_load": load,
            "relaxation": relax,
            "signal_quality": 90.0,
            "idx_engagement": attention * 0.9,
        }
        for i in range(n)
    ]
    payload = {
        "metrics": rows,
        "elapsed_seconds": 120.0,
        "exported_at": 1700000000.0,
        "alpha_peaks": [{"channel": "global", "alpha_peak_hz": alpha_peak}] if alpha_peak else [],
    }
    path.write_text(json.dumps(payload))


def test_linear_trend_recovers_injected_slope():
    values = [50.0 + 3.0 * i for i in range(6)]
    trend = linear_trend(values, "attention")
    assert trend.slope == pytest.approx(3.0, abs=0.01)
    assert trend.direction == "rising"
    assert trend.meaningful
    assert trend.r_squared > 0.99


def test_linear_trend_flat_for_noise():
    rng = np.random.default_rng(1)
    values = list(50.0 + rng.normal(scale=1.5, size=8))
    trend = linear_trend(values, "attention")
    assert not trend.meaningful or abs(trend.slope) < 1.0 or trend.r_squared < 0.5


def test_linear_trend_needs_two_points():
    assert linear_trend([55.0], "attention").sessions == 1
    assert not linear_trend([], "attention").meaningful


def test_analyze_participant_orders_sessions(tmp_path):
    files = []
    for i, att in enumerate([50.0, 55.0, 60.0]):
        path = tmp_path / f"neurofeedback-experiment-{1000 + i}.json"
        write_session(path, att)
        files.append(path)
    result = analyze_participant("P-test", files)
    assert len(result.points) == 3
    assert [p.index for p in result.points] == [0, 1, 2]
    attention_trend = next(t for t in result.trends if t.metric == "attention")
    assert attention_trend.direction == "rising"
    assert attention_trend.slope > 3.0


def test_analyze_participant_skips_broken_files(tmp_path):
    good = tmp_path / "neurofeedback-experiment-1000.json"
    write_session(good, 55.0)
    bad = tmp_path / "neurofeedback-experiment-1001.json"
    bad.write_text("{not json")
    result = analyze_participant("P-test", [good, bad])
    assert len(result.points) == 1


def test_alpha_peak_trend_included_when_present(tmp_path):
    files = []
    for i, peak in enumerate([10.0, 10.4, 10.8]):
        path = tmp_path / f"neurofeedback-experiment-{2000 + i}.json"
        write_session(path, 55.0, alpha_peak=peak)
        files.append(path)
    result = analyze_participant("P-test", files)
    peak_trend = next((t for t in result.trends if t.metric == "alpha_peak_hz"), None)
    assert peak_trend is not None
    assert peak_trend.slope == pytest.approx(0.4, abs=0.01)


def test_cohort_summary_aggregates_slopes(tmp_path):
    results = []
    for pidx, base in enumerate([50.0, 55.0]):
        files = []
        for i in range(4):
            path = tmp_path / f"p{pidx}-neurofeedback-experiment-{3000 + i}.json"
            write_session(path, base + 2.0 * i)
            files.append(path)
        results.append(analyze_participant(f"P-{pidx}", files))
    cohort = cohort_summary(results)
    assert cohort["attention"]["participants"] == 2
    assert cohort["attention"]["rising"] == 2
    assert cohort["attention"]["slope_mean"] == pytest.approx(2.0, abs=0.3)


def test_render_longitudinal_png_produces_image(tmp_path):
    files = []
    for i in range(4):
        path = tmp_path / f"neurofeedback-experiment-{4000 + i}.json"
        write_session(path, 50.0 + 2.0 * i, alpha_peak=10.0 + 0.2 * i)
        files.append(path)
    result = analyze_participant("P-demo", files)
    png = render_longitudinal_png(result)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 15000


def test_real_export_shape_integrates(monkeypatch, tmp_path):
    """End-to-end: controller export files are valid longitudinal inputs."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController
    from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("open_emotiv.controllers.session.render_brain_png", lambda *_a, **_k: b"")
    ctl = SessionController(BrainImageProvider())
    ctl.spec = ExperimentSpec(
        name="tiny",
        phases=(ExperimentPhase("baseline", "Baseline", "", 4.0),),
    )
    ctl.startExperiment()
    for _ in range(40):
        ctl._tick()
    ctl.exportSession()
    out = tmp_path / "Documents" / "open-emotiv"
    exports = sorted(out.glob("neurofeedback-experiment-*.json"))
    exports = [p for p in exports if not p.name.endswith("-annotations.json")]
    assert exports
    result = analyze_participant("P-e2e", exports)
    assert len(result.points) == 1
    assert result.points[0].attention > 0
    assert result.points[0].alpha_peak_hz > 0  # export carries alpha peaks now


def test_controller_longitudinal_after_two_exports(monkeypatch, tmp_path):
    """Two exported sessions for one participant activate the longitudinal view."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController
    from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("open_emotiv.controllers.session.render_brain_png", lambda *_a, **_k: b"")
    ctl = SessionController(BrainImageProvider())
    ctl.spec = ExperimentSpec(
        name="tiny",
        phases=(ExperimentPhase("baseline", "Baseline", "", 4.0),),
    )
    ctl.createParticipant("longit")
    assert ctl.participant_id == "P-longit"
    import time as _time

    for round_index in range(2):
        ctl.startExperiment()
        for _ in range(40):
            ctl._tick()
        ctl.exportSession()
        assert ctl.completed
        ctl.stop()
        ctl.reset()
        # distinct export timestamps so filenames never collide
        _time.sleep(1.1) if round_index == 0 else None

    assert ctl.longitudinalSessions == 2
    assert ctl.longitudinalReady
    metrics = {row["metric"] for row in ctl.longitudinalModel}
    assert "attention" in metrics
    assert ctl.cohortModel  # cohort covers at least this one participant
    attention_cohort = next(r for r in ctl.cohortModel if r["metric"] == "attention")
    assert attention_cohort["participants"] == 1
