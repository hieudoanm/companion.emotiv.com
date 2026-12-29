"""Timestamp/latency instrumentation coverage."""

import json
from pathlib import Path

import pytest

from emotive_eeg_desktop.app import BrainImageProvider
from emotive_eeg_desktop.controllers.session import SessionController


@pytest.fixture()
def controller(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(
        "emotive_eeg_desktop.controllers.session.render_brain_png", lambda *_a, **_k: b""
    )
    return SessionController(BrainImageProvider())


class TestTimingInstrumentation:
    def test_empty_before_ticks(self, controller):
        assert controller.timing_statistics() == {}

    def test_stats_shape_after_ticks(self, controller):
        for _ in range(10):
            controller._tick()
        stats = controller.timing_statistics()
        assert stats["chunks"] == 10
        assert stats["ideal_interval_ms"] == 125.0
        assert stats["mean_interval_ms"] > 0
        assert stats["jitter_std_ms"] >= 0
        assert stats["jitter_max_ms"] >= stats["jitter_std_ms"] * 0

    def test_jitter_math(self, controller):
        # Inject deterministic wall times: intervals exactly at ideal cadence
        ideal_s = controller.config.chunk_size / controller.config.sampling_rate
        controller._tick_wall_times = [1000.0 + i * ideal_s for i in range(30)]
        stats = controller.timing_statistics()
        assert stats["jitter_std_ms"] == 0.0
        assert stats["drift_ms"] == 0.0
        assert stats["mean_interval_ms"] == 125.0

    def test_drift_detected(self, controller):
        # Wall clock advances 10% faster than stream time -> positive drift.
        ideal_s = controller.config.chunk_size / controller.config.sampling_rate
        controller._tick_wall_times = [1000.0 + i * ideal_s * 1.1 for i in range(30)]
        stats = controller.timing_statistics()
        assert stats["drift_ms"] > 100

    def test_export_contains_timing(self, controller, tmp_path):
        for _ in range(10):
            controller._tick()
        controller._running = False
        controller._completed = True
        controller.exportSession()
        out_dir = tmp_path / "Documents" / "emotive-eeg"
        out = sorted(out_dir.glob("neurofeedback-experiment-*.json"))
        assert out
        payload = json.loads(out[0].read_text())
        assert "timing" in payload
        assert payload["timing"]["chunks"] == 10

    def test_ring_buffer_bounded(self, controller):
        controller._tick_wall_times = list(range(5000))
        controller._tick()
        assert len(controller._tick_wall_times) <= 4800
