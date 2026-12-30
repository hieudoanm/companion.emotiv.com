"""Hub live relay — the hub as rendezvous for anywhere companion access."""

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openemotiv_hub.server import HubServer
from openemotiv_hub.store import LiveStore


def req(server, path, method="GET", payload=None, token=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"{server.url}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def raw_get(server, path):
    with urllib.request.urlopen(f"{server.url}{path}") as resp:
        return resp.status, resp.headers.get("Content-Type"), resp.read()


@pytest.fixture
def hub(tmp_path):
    server = HubServer(tmp_path, admin_token="admin-secret", host="127.0.0.1", port=0)
    server.start()
    yield server
    server.stop()


@pytest.fixture
def token(hub):
    return hub.tokens.create("researcher-anna")


def snapshot(running=True, attention=61.0):
    return {
        "status": {"running": running, "phase": "baseline", "elapsed": 42.0, "status": "recording"},
        "metrics": {"attention": attention, "signal_quality": 90},
        "events": [{"time": 1.0, "type": "phase_started"}],
    }


# --- live store ------------------------------------------------------------


def test_live_store_publish_state_and_drain():
    store = LiveStore()
    store.publish("anna", snapshot())
    state = store.state("anna")
    assert state["status"]["running"] is True
    assert state["metrics"]["attention"] == 61.0
    assert len(state["events"]) == 1
    assert state["stale"] is False
    store.push_command("anna", {"action": "start"})
    drained = store.drain_commands("anna")
    assert [c["action"] for c in drained] == ["start"]
    assert store.drain_commands("anna") == []


def test_live_store_stale_state_reports_offline():
    store = LiveStore(stale_after=0.01)
    store.publish("anna", snapshot())
    time.sleep(0.02)
    state = store.state("anna")
    assert state["stale"] is True
    assert state["status"]["running"] is False
    assert "offline" in state["status"]["status"]
    assert state["metrics"] == {}  # stale metrics must not present as live


def test_live_store_events_bounded():
    store = LiveStore(max_events=10)
    store.publish("anna", {"events": [{"i": i} for i in range(50)]})
    assert len(store.state("anna")["events"]) == 10


def test_live_store_latest_member_is_most_recent():
    store = LiveStore()
    store.publish("anna", snapshot())
    store.publish("ben", snapshot())
    assert store.latest_member() == "ben"


# --- relay endpoints -------------------------------------------------------


def test_publish_and_relayed_companion_contract(hub, token):
    code, _ = req(hub, "/v1/relay/publish", "POST", snapshot(), token)
    assert code == 200
    _, status = req(hub, "/v1/status", token=token)
    assert status["status"]["running"] is True
    assert status["status"]["phase"] == "baseline"
    _, metrics = req(hub, "/v1/metrics/latest", token=token)
    assert metrics["metrics"]["attention"] == 61.0
    _, events = req(hub, "/v1/events?limit=5", token=token)
    assert len(events["events"]) == 1


def test_relayed_endpoints_require_member_token(hub):
    for path in ["/v1/status", "/v1/metrics/latest", "/v1/events", "/v1/relay"]:
        code, _ = req(hub, path)
        assert code == 401, path
    code, _ = req(hub, "/v1/relay/publish", "POST", snapshot())
    assert code == 401


def test_no_publisher_reports_idle_not_error(hub, token):
    code, status = req(hub, "/v1/status", token=token)
    assert code == 200
    assert status["status"]["running"] is False
    _, metrics = req(hub, "/v1/metrics/latest", token=token)
    assert metrics["metrics"] == {}


def test_commands_queue_for_publisher_and_drain_once(hub, token):
    req(hub, "/v1/relay/publish", "POST", snapshot(), token)
    code, queued = req(hub, "/v1/session/start", "POST", {}, token)
    assert code == 202
    assert queued["target"] == "researcher-anna"
    req(hub, "/v1/markers", "POST", {"label": "observed blink"}, token)
    _, drained = req(hub, "/v1/relay/commands", token=token)
    actions = [c["action"] for c in drained["commands"]]
    assert actions == ["start", "marker"]
    marker = drained["commands"][1]
    assert marker["label"] == "observed blink"
    _, empty = req(hub, "/v1/relay/commands", token=token)
    assert empty["commands"] == []


def test_command_without_live_desktop_is_503(hub, token):
    code, err = req(hub, "/v1/session/start", "POST", {}, token)
    assert code == 503
    assert "no live desktop" in err["error"]


def test_multi_publisher_selection_with_pub_param(hub):
    tok_a = hub.tokens.create("anna")
    tok_b = hub.tokens.create("ben")
    req(hub, "/v1/relay/publish", "POST", snapshot(attention=10.0), tok_a)
    req(hub, "/v1/relay/publish", "POST", snapshot(attention=99.0), tok_b)
    # default target: most recent publisher (ben)
    _, metrics = req(hub, "/v1/metrics/latest", token=tok_a)
    assert metrics["metrics"]["attention"] == 99.0
    # explicit selection
    _, metrics = req(hub, "/v1/metrics/latest?pub=anna", token=tok_b)
    assert metrics["metrics"]["attention"] == 10.0
    _, listing = req(hub, "/v1/relay", token=tok_a)
    members = {p["member"] for p in listing["publishers"]}
    assert members == {"anna", "ben"}


def test_publishers_listing_shows_running_state(hub, token):
    req(hub, "/v1/relay/publish", "POST", snapshot(), token)
    _, listing = req(hub, "/v1/relay", token=token)
    publisher = listing["publishers"][0]
    assert publisher["member"] == "researcher-anna"
    assert publisher["running"] is True
    assert publisher["age"] < 5


# --- companion PWA shell ---------------------------------------------------


def test_companion_page_served_unauthenticated_static_shell(hub):
    code, content_type, body = raw_get(hub, "/companion")
    assert code == 200
    assert "text/html" in content_type
    assert b"Emotiv Companion" in body
    assert b"serviceWorker" in body


def test_pwa_assets_served(hub):
    _, content_type, manifest = raw_get(hub, "/manifest.webmanifest")
    assert "manifest" in content_type
    parsed = json.loads(manifest)
    assert parsed["display"] == "standalone"
    assert parsed["icons"]
    _, content_type, sw = raw_get(hub, "/sw.js")
    assert "javascript" in content_type
    assert b"caches.open" in sw
    code, content_type, icon = raw_get(hub, "/icon.png")
    assert content_type == "image/png"
    assert icon[:4] == b"\x89PNG"


def test_service_worker_never_caches_api(hub):
    _, _, sw = raw_get(hub, "/sw.js")
    assert b"/v1/" in sw  # the exclusion guard must be present
