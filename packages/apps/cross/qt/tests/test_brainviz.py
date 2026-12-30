"""BrainViz batch — interactive 3D visualization with band decomposition."""

import numpy as np
import pytest

from open_emotiv.core.metrics import compute_metrics
from open_emotiv.core.stream import CHANNELS
from open_emotiv.core.viz import render_brain_png


def oscillating(freq: float, n: int = 512, rate: int = 128) -> np.ndarray:
    t = np.arange(n) / rate
    return np.asarray([np.sin(2 * np.pi * freq * t) for _ in CHANNELS])


def test_channel_band_power_covers_all_bands_and_channels():
    snapshot = compute_metrics(oscillating(10.0), 128)
    assert set(snapshot.channel_band_power) == {"delta", "theta", "alpha", "beta", "gamma"}
    for band_power in snapshot.channel_band_power.values():
        assert set(band_power) == set(CHANNELS)
        assert all(v >= 0 for v in band_power.values())


def test_channel_band_power_isolates_injected_rhythm():
    snapshot = compute_metrics(oscillating(10.0), 128)
    alpha_total = sum(snapshot.channel_band_power["alpha"].values())
    delta_total = sum(snapshot.channel_band_power["delta"].values())
    assert alpha_total > 5 * delta_total


def test_render_brain_png_accepts_band_and_view_params():
    power = {ch: 1.0 for ch in CHANNELS}
    png = render_brain_png(power, 50.0, 50.0, azim=30.0, elev=45.0, band="alpha")
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_brain_png_rotation_changes_pixels():
    power = {ch: 1.0 for ch in CHANNELS}
    front = render_brain_png(power, 50.0, 50.0, azim=0.0)
    back = render_brain_png(power, 50.0, 50.0, azim=180.0)
    assert front != back


# -- controller viz state ------------------------------------------------------


@pytest.fixture
def controller(monkeypatch, tmp_path):
    from pathlib import Path

    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    renders = []
    import open_emotiv.controllers.session as session_mod

    real = session_mod.render_brain_png

    def spy(*args, **kwargs):
        renders.append(kwargs)
        return b""

    monkeypatch.setattr(session_mod, "render_brain_png", spy)
    ctl = SessionController(BrainImageProvider())
    ctl.renders = renders  # type: ignore[attr-defined]
    return ctl


def test_set_viz_band_switches_and_rerenders(controller):
    controller.startExperiment()
    controller._tick()
    before = len(controller.renders)
    controller.setVizBand("theta")
    assert controller.vizBand == "theta"
    assert len(controller.renders) > before
    assert controller.renders[-1].get("band") == "theta"
    controller.stop()


def test_set_viz_band_rejects_unknown_band(controller):
    controller.startExperiment()
    controller.setVizBand("ultrasound")
    assert controller.vizBand == "composite"
    controller.stop()


def test_rotate_viz_wraps_azimuth_and_clamps_elevation(controller):
    controller.startExperiment()
    controller._tick()
    controller.rotateViz(400.0, 0.0)
    assert controller.vizAzim == pytest.approx((-62.0 + 400.0) % 360.0)
    controller.rotateViz(0.0, 200.0)
    assert controller.vizElev == 85.0
    controller.rotateViz(0.0, -400.0)
    assert controller.vizElev == -85.0
    controller.stop()


def test_band_view_uses_band_power_not_composite(controller):
    controller.startExperiment()
    for _ in range(3):
        controller._tick()
    controller.setVizBand("alpha")
    # the channel-power mapping passed to the renderer must come from the
    # per-band decomposition, not the composite channel_power
    snapshot = controller._snapshot
    if snapshot and snapshot.channel_band_power.get("alpha"):
        assert controller._viz_channel_power() == dict(snapshot.channel_band_power["alpha"])
    controller.setVizBand("composite")
    assert controller._viz_channel_power() == dict(controller._snapshot.channel_power)
    controller.stop()
