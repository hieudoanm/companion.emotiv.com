"""Live relay — desktop publishes to the hub, companions anywhere control back."""

import json
import queue
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from open_emotiv.core.hub import HubClient, load_hub_config, save_hub_config
from open_emotiv.core.hubrelay import HubRelay

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "server"))

from openemotiv_hub.server import HubServer


@pytest.fixture
def hub(tmp_path):
    server = HubServer(tmp_path / "hubdata", admin_token="adm", host="127.0.0.1", port=0)
    server.start()
    token = server.tokens.create("tester")
    yield server, token
    server.stop()


def hub_get(server, path, token):
    request = urllib.request.Request(
        f"{server.url}{path}", headers={"Authorization": f"Bearer {token}"}
    )
    with urllib.request.urlopen(request) as resp:
        return json.loads(resp.read())


def hub_post(server, path, token, payload):
    request = urllib.request.Request(
        f"{server.url}{path}",
        method="POST",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as resp:
        return json.loads(resp.read())


@pytest.fixture
def controller(monkeypatch, tmp_path):
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path as P

    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController

    monkeypatch.setattr(P, "home", lambda: tmp_path)
    monkeypatch.setattr("open_emotiv.controllers.session.render_brain_png", lambda *_a, **_k: b"")
    ctl = SessionController(BrainImageProvider())
    yield ctl
    ctl.disableHubLiveRelay()
    ctl.disableMobileCompanion()


# --- client relay methods ---------------------------------------------------


def test_publish_live_roundtrip_through_hub(hub):
    server, token = hub
    client = HubClient(server.url, token)
    client.publish_live(
        {"running": True, "phase": "baseline", "elapsed": 10.0},
        {"attention": 55.0},
        [{"time": 1.0, "type": "marker"}],
    )
    status = hub_get(server, "/v1/status", token)
    assert status["status"]["running"] is True
    assert status["status"]["phase"] == "baseline"
    metrics = hub_get(server, "/v1/metrics/latest", token)
    assert metrics["metrics"]["attention"] == 55.0


def test_drain_relay_commands_returns_queued(hub):
    server, token = hub
    client = HubClient(server.url, token)
    client.publish_live({"running": True}, {}, [])
    hub_post(server, "/v1/session/start", token, {})
    commands = client.drain_relay_commands()
    assert [c["action"] for c in commands] == ["start"]
    assert client.drain_relay_commands() == []


# --- relay worker -----------------------------------------------------------


def test_relay_worker_cycle_publishes_and_translates_commands(hub):
    server, token = hub
    client = HubClient(server.url, token)
    command_queue: queue.Queue = queue.Queue()
    relay = HubRelay(client, command_queue)
    relay.update_snapshot({"running": True, "phase": "task"}, {"attention": 61.0}, [])
    # companion queues commands before the desktop's first drain
    client.publish_live({"running": True}, {}, [])  # make a publisher exist
    hub_post(server, "/v1/session/stop", token, {})
    hub_post(server, "/v1/markers", token, {"label": "phone note"})

    relay.cycle()

    assert relay.publishes == 1
    assert relay.last_error == ""
    actions = []
    while not command_queue.empty():
        actions.append(command_queue.get_nowait())
    assert ("session/stop", {}) in actions
    assert ("marker", {"label": "phone note"}) in actions
    # the relayed state is visible hub-side
    assert hub_get(server, "/v1/status", token)["status"]["phase"] == "task"


def test_relay_worker_ignores_unknown_actions(hub):
    server, token = hub
    client = HubClient(server.url, token)
    command_queue: queue.Queue = queue.Queue()
    relay = HubRelay(client, command_queue)
    client.publish_live({"running": True}, {}, [])
    server.live.push_command("tester", {"action": "self-destruct"})
    relay.cycle()
    assert command_queue.empty()


def test_relay_worker_survives_hub_outage(tmp_path):
    client = HubClient("http://127.0.0.1:9", "tok", timeout=0.5)
    command_queue: queue.Queue = queue.Queue()
    relay = HubRelay(client, command_queue, interval=0.05)
    relay.update_snapshot({"running": True}, {}, [])
    relay.start()
    time.sleep(0.2)
    relay.stop()
    # best-effort contract: errors are recorded, never raised into the app
    assert relay.last_error
    assert not relay.running


def test_relay_worker_threaded_publish_loop(hub):
    server, token = hub
    client = HubClient(server.url, token)
    command_queue: queue.Queue = queue.Queue()
    relay = HubRelay(client, command_queue, interval=0.05)
    relay.update_snapshot({"running": True}, {"attention": 1.0}, [])
    relay.start()
    deadline = time.time() + 3
    while relay.publishes < 2 and time.time() < deadline:
        time.sleep(0.02)
    relay.stop()
    assert relay.publishes >= 2
    assert hub_get(server, "/v1/status", token)["status"]["running"] is True


# --- settings persistence ---------------------------------------------------


def test_live_flag_persists_in_hub_config(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "open_emotiv.core.hub.hub_settings_path", lambda: tmp_path / "settings.json"
    )
    save_hub_config("http://hub:8770", "oeh_x", live=True)
    config = load_hub_config()
    assert config["live"] is True
    save_hub_config("http://hub:8770", "oeh_x", live=False)
    assert load_hub_config()["live"] is False


# --- controller integration -------------------------------------------------


def test_controller_enable_relay_publishes_state(controller, hub):
    server, token = hub
    controller.configureHub(server.url, token)
    assert controller.enableHubLiveRelay() is True
    assert controller.hubLiveActive
    deadline = time.time() + 3
    relay = controller._hub_relay
    while relay.publishes < 1 and time.time() < deadline:
        controller._update_hub_relay()
        time.sleep(0.05)
    assert relay.publishes >= 1
    controller.disableHubLiveRelay()
    assert not controller.hubLiveActive


def test_controller_relay_requires_configuration(controller):
    controller._hub_url = ""
    controller._hub_token = ""
    assert controller.enableHubLiveRelay() is False
    assert not controller.hubLiveActive


# --- PWA shell drift guard ---------------------------------------------------


def test_hub_static_companion_matches_desktop_page():
    """The hub serves the same companion shell — drift breaks phones silently."""
    from open_emotiv.core.mobile import MANIFEST_JSON, MOBILE_PAGE, SERVICE_WORKER_JS

    static = (
        Path(__file__).resolve().parent.parent.parent.parent.parent
        / "server"
        / "openemotiv_hub"
        / "static"
    )
    assert (static / "companion.html").read_text() == MOBILE_PAGE
    assert (static / "manifest.webmanifest").read_text() == MANIFEST_JSON
    assert (static / "sw.js").read_text() == SERVICE_WORKER_JS


def test_pwa_shell_is_self_contained_and_installable():
    from open_emotiv.core.mobile import MANIFEST_JSON, MOBILE_PAGE

    assert "manifest.webmanifest" in MOBILE_PAGE
    assert "serviceWorker" in MOBILE_PAGE
    assert "apple-mobile-web-app-capable" in MOBILE_PAGE
    manifest = json.loads(MANIFEST_JSON)
    assert manifest["display"] == "standalone"
    assert manifest["icons"][0]["src"] == "/icon.png"


def test_desktop_api_serves_pwa_assets(controller):
    api = controller.start_api(port=0)
    try:
        for path, expected in [
            ("/manifest.webmanifest", b"standalone"),
            ("/sw.js", b"caches.open"),
            ("/icon.png", b"\x89PNG"),
        ]:
            with urllib.request.urlopen(f"{api.url}{path}") as resp:
                assert resp.status == 200
                assert expected in resp.read()
    finally:
        api.stop()
        controller.api_server = None
