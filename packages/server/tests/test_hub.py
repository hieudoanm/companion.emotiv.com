"""Self-hosted hub — token auth, session archive, admin controls."""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openemotiv_hub.server import HubServer
from openemotiv_hub.store import SessionStore, TokenStore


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


@pytest.fixture
def hub(tmp_path):
    server = HubServer(tmp_path, admin_token="admin-secret", host="127.0.0.1", port=0)
    server.start()
    yield server
    server.stop()


@pytest.fixture
def member_token(hub):
    return hub.tokens.create("researcher-anna")


def export_payload(marker="x"):
    return {
        "experiment": "attention study",
        "participant": "P-01",
        "elapsed_seconds": 300.0,
        "metrics": [{"time": 0.0, "attention": 50.0, "note": marker}],
    }


# --- token store -----------------------------------------------------------


def test_token_minted_once_resolvable_and_revocable(tmp_path):
    store = TokenStore(tmp_path / "tokens.json")
    token = store.create("anna")
    assert token.startswith("oeh_")
    assert store.resolve(token)["member"] == "anna"
    assert store.resolve("wrong") is None
    # raw tokens are never written to disk — only hashes
    assert token not in (tmp_path / "tokens.json").read_text()
    assert store.revoke("anna")
    assert store.resolve(token) is None
    assert not store.revoke("anna")  # second revoke reports no change


def test_token_requires_member_name(tmp_path):
    store = TokenStore(tmp_path / "tokens.json")
    with pytest.raises(ValueError):
        store.create("   ")


def test_upload_counting(tmp_path):
    store = TokenStore(tmp_path / "tokens.json")
    token = store.create("anna")
    store.record_upload(token)
    store.record_upload(token)
    assert store.members()[0]["uploads"] == 2
    assert "hash" not in store.members()[0]  # admin listing never leaks hashes


# --- session store -----------------------------------------------------------


def test_session_put_get_dedup(tmp_path):
    store = SessionStore(tmp_path / "s")
    record = store.put(export_payload(), "anna")
    again = store.put(export_payload(), "anna")  # identical content — same id
    assert record["id"] == again["id"]
    assert len(list((tmp_path / "s").glob("*.json"))) == 2  # payload + meta, deduplicated
    fetched = store.get(record["id"])
    assert fetched["participant"] == "P-01"
    assert store.get("nonexistent") is None
    assert store.get("../etc/passwd") is None  # path traversal rejected


def test_session_requires_metrics(tmp_path):
    store = SessionStore(tmp_path / "s")
    with pytest.raises(ValueError, match="metrics"):
        store.put({"nothing": True}, "anna")


def test_session_delete(tmp_path):
    store = SessionStore(tmp_path / "s")
    record = store.put(export_payload(), "anna")
    assert store.delete(record["id"])
    assert store.get(record["id"]) is None
    assert not store.delete(record["id"])


# --- http endpoints ----------------------------------------------------------


def test_health(hub):
    status, payload = req(hub, "/health")
    assert status == 200
    assert payload["service"] == "openemotiv-hub"


def test_upload_requires_token(hub):
    status, _ = req(hub, "/v1/sessions", "POST", export_payload())
    assert status == 401
    status, _ = req(hub, "/v1/sessions", "POST", export_payload(), token="wrong")
    assert status == 401


def test_upload_list_download_roundtrip(hub, member_token):
    status, payload = req(hub, "/v1/sessions", "POST", export_payload(), token=member_token)
    assert status == 201
    session_id = payload["record"]["id"]
    assert payload["record"]["member"] == "researcher-anna"

    status, payload = req(hub, "/v1/sessions", token=member_token)
    assert status == 200
    assert len(payload["sessions"]) == 1

    status, payload = req(hub, f"/v1/sessions/{session_id}", token=member_token)
    assert status == 200
    assert payload["session"]["participant"] == "P-01"

    # upload counting reflects in the member listing
    status, payload = req(hub, "/v1/members", token=member_token)
    assert payload["members"][0]["uploads"] == 1


def test_team_visibility_across_members(hub):
    anna = hub.tokens.create("anna")
    ben = hub.tokens.create("ben")
    req(hub, "/v1/sessions", "POST", export_payload(), token=anna)
    status, payload = req(hub, "/v1/sessions", token=ben)
    assert len(payload["sessions"]) == 1  # the lab shares one archive


def test_delete_owner_only_or_admin(hub):
    anna = hub.tokens.create("anna")
    ben = hub.tokens.create("ben")
    _, payload = req(hub, "/v1/sessions", "POST", export_payload(), token=anna)
    session_id = payload["record"]["id"]

    status, _ = req(hub, f"/v1/sessions/{session_id}", "DELETE", token=ben)
    assert status == 403  # not the owner

    status, _ = req(hub, f"/v1/sessions/{session_id}", "DELETE", token=anna)
    assert status == 200  # owner can delete

    _, payload = req(hub, "/v1/sessions", "POST", export_payload("y"), token=anna)
    other_id = payload["record"]["id"]
    status, _ = req(hub, f"/v1/sessions/{other_id}", "DELETE", token="admin-secret")
    assert status == 200  # admin can delete anything


def test_admin_token_lifecycle(hub):
    # members cannot mint tokens
    anna = hub.tokens.create("anna")
    status, _ = req(hub, "/v1/admin/tokens", "POST", {"member": "mallory"}, token=anna)
    assert status == 403

    # admin mints a token — returned exactly once
    status, payload = req(hub, "/v1/admin/tokens", "POST", {"member": "newbie"}, token="admin-secret")
    assert status == 201
    minted = payload["token"]
    assert minted.startswith("oeh_")

    # the minted token works
    status, _ = req(hub, "/v1/sessions", token=minted)
    assert status == 200

    # admin revokes by member name
    status, _ = req(hub, "/v1/admin/tokens/newbie", "DELETE", token="admin-secret")
    assert status == 200
    status, _ = req(hub, "/v1/sessions", token=minted)
    assert status == 401  # revoked tokens die immediately


def test_admin_listing_requires_admin(hub, member_token):
    assert req(hub, "/v1/admin/tokens", token=member_token)[0] == 403
    status, payload = req(hub, "/v1/admin/tokens", token="admin-secret")
    assert status == 200
    assert any(m["member"] == "researcher-anna" for m in payload["members"])


def test_console_pages_served(hub):
    for path in ("/", "/admin"):
        request = urllib.request.Request(f"{hub.url}{path}")
        with urllib.request.urlopen(request) as resp:
            html = resp.read().decode()
        assert resp.status == 200
        assert "Emotiv Companion Hub" in html or "Hub admin" in html


def test_bad_json_400(hub, member_token):
    request = urllib.request.Request(
        f"{hub.url}/v1/sessions", data=b"{broken", method="POST",
        headers={"Authorization": f"Bearer {member_token}", "Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(request)
        code = 200
    except urllib.error.HTTPError as exc:
        code = exc.code
    assert code == 400


def test_invalid_session_payload_400(hub, member_token):
    status, payload = req(hub, "/v1/sessions", "POST", {"no": "metrics"}, token=member_token)
    assert status == 400
    assert "metrics" in payload["error"]
