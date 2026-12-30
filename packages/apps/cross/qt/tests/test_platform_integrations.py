"""Tests for the Emotiv One-style open platform interoperability layer."""

import json
import queue
import socket
import urllib.request

import numpy as np

from open_emotiv.core.api import EmotivCompanionApiServer
from open_emotiv.core.cloud import LocalCloudStore
from open_emotiv.core.insights import generate_session_insights, performance_metrics
from open_emotiv.core.lsl_outlet import LSLEegOutlet, LSLMetricsOutlet
from open_emotiv.core.osc import OscBridge, osc_message


def test_osc_message_encoding_contains_address_tags_and_float():
    packet = osc_message("/openemotiv/metrics/attention", [72.5])
    assert packet.startswith(b"/openemotiv/metrics/attention")
    assert b",f" in packet
    assert len(packet) % 4 == 0


def test_osc_bridge_sends_metrics_over_udp():
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.bind(("127.0.0.1", 0))
    receiver.settimeout(1)
    bridge = OscBridge(port=receiver.getsockname()[1], enabled=True)

    class Snapshot:
        attention = 70.0
        flow = 60.0
        cognitive_load = 30.0
        relaxation = 55.0

    assert bridge.send_metrics(Snapshot(), 90.0, reward=0.5) == 6
    data, _ = receiver.recvfrom(4096)
    assert b"/openemotiv/metrics/attention" in data
    receiver.close()
    bridge.close()


def test_local_api_status_metrics_events_and_command_queue():
    commands = queue.Queue()
    api = EmotivCompanionApiServer(
        lambda: {"running": True, "source": "replay"},
        lambda: {"attention": 66.0},
        lambda limit: [{"type": "marker", "label": "x"}][:limit],
        commands,
        port=0,
    )
    api.start()
    try:
        with urllib.request.urlopen(f"{api.url}/v1/status", timeout=2) as response:
            payload = json.loads(response.read())
        assert payload["status"]["running"] is True
        request = urllib.request.Request(
            f"{api.url}/v1/markers",
            data=json.dumps({"label": "stimulus"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            assert response.status == 202
        assert commands.get_nowait() == ("marker", {"label": "stimulus"})
    finally:
        api.stop()


def test_local_cloud_store_publishes_verifies_and_syncs(tmp_path):
    source = tmp_path / "session.json"
    source.write_text('{"ok": true}\n')
    store = LocalCloudStore(tmp_path / "cloud")
    published = store.publish([source], session_id="s1")
    assert published["files"][0]["sha256"]
    assert store.verify("s1")
    remote = store.sync_to(tmp_path / "remote")
    assert (remote / "sessions" / "s1" / "session.json").is_file()
    assert (remote / "index.json").is_file()


def test_insights_are_transparent_and_phase_aware():
    rows = [
        {
            "phase": "baseline",
            "attention": 40.0,
            "flow": 45.0,
            "cognitive_load": 30.0,
            "relaxation": 55.0,
            "signal_quality": 90.0,
            "artifact": False,
            "power_beta": 0.2,
            "power_gamma": 0.05,
            "power_alpha": 0.3,
        },
        {
            "phase": "feedback_1",
            "attention": 65.0,
            "flow": 70.0,
            "cognitive_load": 35.0,
            "relaxation": 50.0,
            "signal_quality": 88.0,
            "artifact": False,
            "power_beta": 0.3,
            "power_gamma": 0.06,
            "power_alpha": 0.25,
        },
    ]
    metrics = performance_metrics(rows)
    assert set(metrics) == {
        "attention",
        "engagement",
        "interest",
        "excitement",
        "stress",
        "relaxation",
    }
    insights = generate_session_insights(rows, [{"outcome": "hit"}], {})
    assert insights["attention_by_phase"]["feedback_1"] == 65.0
    assert "not cloud inference" in insights["method"]
    assert insights["confidence"] == "high"


class FakeOutlet:
    def __init__(self):
        self.samples = []
        self.chunks = []

    def push_sample(self, sample):
        self.samples.append(sample)

    def push_chunk(self, chunk):
        self.chunks.append(chunk)


def test_lsl_outlets_accept_injected_outlets():
    class Snapshot:
        attention = 1
        flow = 2
        cognitive_load = 3
        relaxation = 4

    metrics_outlet = FakeOutlet()
    LSLMetricsOutlet(metrics_outlet).push(Snapshot(), 5, 6)
    assert metrics_outlet.samples == [[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]]

    eeg_outlet = FakeOutlet()
    LSLEegOutlet(outlet=eeg_outlet).push_chunk(np.ones((2, 14), dtype=np.float32))
    assert np.asarray(eeg_outlet.chunks[0]).shape == (2, 14)


def test_session_controller_integrates_local_api(qapp):
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController

    ctl = SessionController(BrainImageProvider())
    api = ctl.start_api(port=0)
    try:
        with urllib.request.urlopen(f"{api.url}/v1/metrics/latest", timeout=2) as response:
            payload = json.loads(response.read())
        assert payload["ok"] is True
        assert "attention" in payload["metrics"]
        request = urllib.request.Request(
            f"{api.url}/v1/markers",
            data=json.dumps({"label": "integration-test"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            assert response.status == 202
        ctl._drain_api_commands()
        assert any(event.get("label") == "integration-test" for event in ctl.api_events(10))
    finally:
        ctl.disableLocalApi()


def test_publish_last_export_uses_local_cloud(qapp, monkeypatch, tmp_path):
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController

    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    ctl = SessionController(BrainImageProvider())
    exported = tmp_path / "session.json"
    exported.write_text("{}\n")
    ctl._last_export_files = [exported]
    ctl._last_export_session_id = "session"
    published = ctl.publishLastExport()
    assert published
    assert (tmp_path / "Documents" / "open-emotiv" / "cloud" / "sessions" / "session").is_dir()
