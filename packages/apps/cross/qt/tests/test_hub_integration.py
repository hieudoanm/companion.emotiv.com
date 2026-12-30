"""Desktop ↔ self-hosted hub integration contracts."""

import json
import sys
from pathlib import Path

import pytest

from open_emotiv.core.hub import HubClient, HubError, load_hub_config, save_hub_config

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "server"))

from openemotiv_hub.server import HubServer


@pytest.fixture
def hub(tmp_path):
    server = HubServer(tmp_path / "hubdata", admin_token="adm", host="127.0.0.1", port=0)
    server.start()
    token = server.tokens.create("tester")
    yield server, token
    server.stop()


def export_file(tmp_path):
    path = tmp_path / "session.json"
    path.write_text(
        json.dumps(
            {
                "experiment": "integration",
                "participant": "P-x",
                "elapsed_seconds": 60.0,
                "metrics": [{"time": 0.0, "attention": 42.0}],
            }
        )
    )
    return path


def test_client_requires_url_scheme_and_token():
    with pytest.raises(HubError, match="http"):
        HubClient("hub.local:8770", "tok")
    with pytest.raises(HubError, match="token"):
        HubClient("http://localhost:8770", "  ")


def test_publish_roundtrip(hub, tmp_path):
    server, token = hub
    client = HubClient(server.url, token)
    assert client.health()
    record = client.publish_session(export_file(tmp_path))
    assert record["member"] == "tester"
    assert record["id"]
    sessions = client.list_sessions()
    assert len(sessions) == 1
    assert sessions[0]["participant"] == "P-x"


def test_wrong_token_raises_hub_error(hub, tmp_path):
    server, _ = hub
    client = HubClient(server.url, "wrong-token")
    with pytest.raises(HubError, match="401"):
        client.publish_session(export_file(tmp_path))


def test_unreachable_hub_raises_hub_error(tmp_path):
    client = HubClient("http://127.0.0.1:9", "tok", timeout=1.0)
    assert not client.health()
    with pytest.raises(HubError, match="unreachable"):
        client.list_sessions()


def test_missing_export_file_raises(tmp_path):
    client = HubClient("http://127.0.0.1:8770", "tok")
    with pytest.raises(HubError, match="cannot read"):
        client.publish_session(tmp_path / "nope.json")


def test_hub_config_persistence(tmp_path, monkeypatch):
    import open_emotiv.core.hub as hub_module

    settings = tmp_path / "settings.json"
    monkeypatch.setattr(hub_module, "hub_settings_path", lambda: settings)
    save_hub_config("http://hub.local:8770", "oeh_test")
    loaded = load_hub_config()
    assert loaded["url"] == "http://hub.local:8770"
    assert loaded["token"] == "oeh_test"
    # token never persisted in cleartext anywhere else — it is in settings by design,
    # exactly like the pairing tokens of the mobile companion
    assert "oeh_test" in settings.read_text()


def test_controller_publish_to_hub(tmp_path, monkeypatch):
    from test_integration import make_controller

    ctl = make_controller(monkeypatch, tmp_path)
    # unconfigured — refuses cleanly
    assert ctl.publishToHub() == ""
    assert "Configure the team server" in ctl._status
    # no export yet — refuses cleanly
    ctl.configureHub("http://127.0.0.1:9", "oeh_x")
    assert ctl.hubConfigured
    assert ctl.hubUrl == "http://127.0.0.1:9"
    assert ctl.publishToHub() == ""
    assert "Export a session" in ctl._status
