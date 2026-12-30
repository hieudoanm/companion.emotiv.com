"""Controller closeout coverage — API/OSC/LSL toggle slots and command draining."""

from __future__ import annotations

from test_integration import make_controller


def test_enable_disable_local_api(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    port = ctl.enableLocalApi()
    assert port > 0
    assert ctl.api_server is not None
    ctl.disableLocalApi()
    assert ctl.api_server is None


def test_enable_disable_osc(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.configureOsc("127.0.0.1", 57121)
    assert ctl.osc.enabled
    assert ctl.osc.port == 57121
    assert "OSC" in ctl._status
    ctl.disableOsc()
    assert not ctl.osc.enabled


def test_enable_lsl_outlets_without_pylsl_reports_unavailable(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    # pylsl is not installed in the test environment — the slot must degrade cleanly
    assert ctl.enableLSLOutlets() is False
    assert ctl._lsl_status == "unavailable"
    assert "LSL" in ctl._status
    ctl.disableLSLOutlets()
    assert ctl._lsl_status == "disabled"


def test_use_replay_sets_source_kind(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    assert not ctl._running
    ctl.useReplay()
    assert ctl.source_kind == "replay"
    assert "replay" in ctl._status.lower()


def test_api_marker_command_drained(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl._api_command_queue.put(("marker", {"label": "external_obs"}))
    before = len(ctl._events)
    ctl._drain_api_commands()
    assert len(ctl._events) == before + 1
    marker = ctl._events[-1]
    assert marker["type"] == "marker"
    assert marker["label"] == "external_obs"


def test_api_annotation_commands_drained(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl._api_command_queue.put(("annotation", {"time": 3.0, "label": "blink", "kind": "artifact"}))
    ctl._drain_api_commands()
    labels = [a.label for a in ctl.annotations.items()]
    assert "blink" in labels
    index = next(i for i, a in enumerate(ctl.annotations.items()) if a.label == "blink")
    ctl._api_command_queue.put(("annotation/remove", {"index": index}))
    ctl._drain_api_commands()
    assert "blink" not in [a.label for a in ctl.annotations.items()]


def test_drain_unknown_action_is_ignored(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl._api_command_queue.put(("nonexistent-action", {}))
    ctl._drain_api_commands()  # must not raise
    ctl._drain_api_commands()  # empty queue exits cleanly


def test_connect_cortex_blocked_while_running(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl._running = True
    ctl.connectCortex()
    assert "Stop the session" in ctl._status
    assert ctl.cortex_stream is None


def test_connect_cortex_failure_surfaces_error(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)

    class FailingStream:
        def __init__(self, config):
            pass

        def connect(self):
            from open_emotiv.core.cortex import CortexError

            raise CortexError("headset offline")

    monkeypatch.setattr("open_emotiv.controllers.session.CortexStream", FailingStream)
    ctl.connectCortex()
    assert ctl.cortex_status == "error"
    assert "headset offline" in ctl.cortex_error


def test_mobile_companion_toggle_roundtrip(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    if ctl.enableMobileCompanion():
        assert ctl.mobileCompanionActive
        assert "#token=" in ctl.mobileCompanionUrl
        ctl.disableMobileCompanion()
        assert not ctl.mobileCompanionActive
    # if the port is taken the slot must report failure rather than crash
