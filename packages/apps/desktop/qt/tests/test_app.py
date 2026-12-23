"""Application shell smoke tests."""

from emotive_eeg_desktop.app import BrainImageProvider, build_engine
from emotive_eeg_desktop.controllers.session import SessionController


def test_qml_shell_loads(qapp):
    engine, controllers = build_engine()
    assert engine.rootObjects(), "Main.qml failed to load"
    assert "session" in controllers


def test_session_controller_tick_updates_metrics(qapp):
    provider = BrainImageProvider()
    ctl = SessionController(provider)
    ctl._tick()
    assert ctl.attention >= 0
    assert len(ctl.channelSeries) == 14
    assert len(ctl.bandPower) == 5
    assert ctl.brainVersion == 1
