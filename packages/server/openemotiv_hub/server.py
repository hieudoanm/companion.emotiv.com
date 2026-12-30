"""Emotiv Companion Hub — self-hosted team server (stdlib only, no dependencies).

Endpoints:
  GET  /health                  service probe
  POST /v1/sessions             upload a session export (member token)
  GET  /v1/sessions             list session metadata for the lab
  GET  /v1/sessions/{id}        download a full session export
  DELETE /v1/sessions/{id}      remove a session (owner or admin)
  GET  /v1/members              lab member listing (member token)
  POST /v1/admin/tokens         mint a member token (admin token)
  GET  /v1/admin/tokens         member/token usage listing (admin token)
  DELETE /v1/admin/tokens/{m}   revoke a member's token (admin token)
  GET  /                        lab console — session browser web UI
  GET  /admin                   admin console — token management web UI
  POST /v1/relay/publish        desktop publishes a live snapshot (member token)
  GET  /v1/relay                live publishers listing (member token)
  GET  /v1/relay/commands       publisher drains its command queue (member token)
  GET  /v1/status               relayed companion contract — live session status
  GET  /v1/metrics/latest       relayed live metrics
  GET  /v1/events               relayed live events (?limit=)
  POST /v1/markers              enqueue a marker for the desktop (member token)
  POST /v1/session/start|stop   enqueue session control for the desktop
  GET  /companion               companion web app — installable PWA shell
  GET  /manifest.webmanifest    PWA manifest
  GET  /sw.js                   PWA service worker
  GET  /icon.png                companion icon

Relayed endpoints mirror the desktop LAN API contract exactly, so the same
companion page works unchanged against both. The publisher is selected with
?pub=<member>; the default is the most recently publishing desktop.

Auth: `Authorization: Bearer <token>`. The admin token arrives via the
HUB_ADMIN_TOKEN environment variable — it is never written to disk.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from openemotiv_hub.store import LiveStore, SessionStore, TokenStore

MAX_BODY = 64 * 1024 * 1024  # session exports with raw metrics can be large
STATIC_DIR = Path(__file__).parent / "static"


class HubServer:
    def __init__(
        self,
        data_dir: str | Path,
        admin_token: str | None = None,
        host: str = "0.0.0.0",
        port: int = 8770,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.tokens = TokenStore(self.data_dir / "tokens.json")
        self.sessions = SessionStore(self.data_dir / "sessions")
        self.live = LiveStore()
        self.admin_token = admin_token if admin_token is not None else os.environ.get("HUB_ADMIN_TOKEN", "")
        self.host = host
        hub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # quiet — container logs stay clean
                pass

            def _send(self, code: int, payload: dict | list) -> None:
                body = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _send_html(self, html: str) -> None:
                body = html.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _send_static(self, name: str, content_type: str) -> None:
                path = STATIC_DIR / name
                if not path.exists():
                    self._send(404, {"ok": False, "error": "not found"})
                    return
                body = path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _relay_target(self) -> str | None:
                pub = parse_qs(urlparse(self.path).query).get("pub", [""])[0]
                return pub or hub.live.latest_member()

            def _bearer(self) -> str:
                header = self.headers.get("Authorization", "")
                return header[7:] if header.startswith("Bearer ") else ""

            def _member(self) -> dict | None:
                return hub.tokens.resolve(self._bearer())

            def _admin(self) -> bool:
                token = self._bearer()
                return bool(hub.admin_token) and token == hub.admin_token

            def _read_json(self) -> dict:
                length = int(self.headers.get("Content-Length", "0") or 0)
                if length > MAX_BODY:
                    raise ValueError("request body too large")
                if length == 0:
                    return {}
                return json.loads(self.rfile.read(length).decode("utf-8"))

            def do_GET(self):  # noqa: N802 — stdlib api
                path = urlparse(self.path).path
                if path == "/health":
                    self._send(200, {"ok": True, "service": "openemotiv-hub"})
                    return
                if path == "/":
                    self._send_html(render_console())
                    return
                if path == "/admin":
                    self._send_html(render_admin())
                    return
                if path == "/companion":
                    self._send_static("companion.html", "text/html; charset=utf-8")
                    return
                if path == "/manifest.webmanifest":
                    self._send_static("manifest.webmanifest", "application/manifest+json")
                    return
                if path == "/sw.js":
                    self._send_static("sw.js", "application/javascript")
                    return
                if path == "/icon.png":
                    self._send_static("icon.png", "image/png")
                    return
                if path == "/v1/relay":
                    if not self._member():
                        self._send(401, {"ok": False, "error": "unauthorized"})
                        return
                    self._send(200, {"ok": True, "publishers": hub.live.publishers()})
                    return
                if path == "/v1/relay/commands":
                    member = self._member()
                    if not member:
                        self._send(401, {"ok": False, "error": "unauthorized"})
                        return
                    self._send(
                        200,
                        {"ok": True, "commands": hub.live.drain_commands(member["member"])},
                    )
                    return
                if path in {"/v1/status", "/v1/metrics/latest", "/v1/events"}:
                    if not self._member():
                        self._send(401, {"ok": False, "error": "unauthorized"})
                        return
                    member_name = self._relay_target()
                    state = hub.live.state(member_name) if member_name else None
                    if state is None:
                        empty = {"running": False, "status": "no live desktop", "phase": "", "elapsed": 0}
                        if path == "/v1/status":
                            self._send(200, {"ok": True, "status": empty})
                        elif path == "/v1/metrics/latest":
                            self._send(200, {"ok": True, "metrics": {}})
                        else:
                            self._send(200, {"ok": True, "events": []})
                        return
                    if path == "/v1/status":
                        self._send(200, {"ok": True, "status": state["status"]})
                    elif path == "/v1/metrics/latest":
                        self._send(200, {"ok": True, "metrics": state["metrics"]})
                    else:
                        limit = int(parse_qs(urlparse(self.path).query).get("limit", ["100"])[0])
                        limit = max(1, min(limit, 500))
                        self._send(200, {"ok": True, "events": state["events"][-limit:]})
                    return
                if path == "/v1/sessions":
                    if not self._member():
                        self._send(401, {"ok": False, "error": "unauthorized"})
                        return
                    self._send(200, {"ok": True, "sessions": hub.sessions.list()})
                    return
                if path.startswith("/v1/sessions/"):
                    if not self._member():
                        self._send(401, {"ok": False, "error": "unauthorized"})
                        return
                    session = hub.sessions.get(path.rsplit("/", 1)[-1])
                    if session is None:
                        self._send(404, {"ok": False, "error": "session not found"})
                    else:
                        self._send(200, {"ok": True, "session": session})
                    return
                if path == "/v1/members":
                    if not self._member():
                        self._send(401, {"ok": False, "error": "unauthorized"})
                        return
                    self._send(200, {"ok": True, "members": hub.tokens.members()})
                    return
                if path == "/v1/admin/tokens":
                    if not self._admin():
                        self._send(403, {"ok": False, "error": "admin token required"})
                        return
                    self._send(200, {"ok": True, "members": hub.tokens.members()})
                    return
                self._send(404, {"ok": False, "error": "not found"})

            def do_POST(self):  # noqa: N802 — stdlib api
                path = urlparse(self.path).path
                try:
                    if path == "/v1/relay/publish":
                        member = self._member()
                        if not member:
                            self._send(401, {"ok": False, "error": "unauthorized"})
                            return
                        hub.live.publish(member["member"], self._read_json())
                        self._send(200, {"ok": True})
                        return
                    if path in {"/v1/markers", "/v1/session/start", "/v1/session/stop"}:
                        member = self._member()
                        if not member:
                            self._send(401, {"ok": False, "error": "unauthorized"})
                            return
                        target = self._relay_target()
                        if not target or hub.live.state(target) is None:
                            self._send(503, {"ok": False, "error": "no live desktop publishing"})
                            return
                        if path == "/v1/markers":
                            payload = self._read_json()
                            command = {"action": "marker", "label": str(payload.get("label", "companion marker"))}
                        else:
                            command = {"action": path.rsplit("/", 1)[-1]}
                        hub.live.push_command(target, command)
                        self._send(202, {"ok": True, "queued": command["action"], "target": target})
                        return
                    if path == "/v1/sessions":
                        member = self._member()
                        if not member:
                            self._send(401, {"ok": False, "error": "unauthorized"})
                            return
                        payload = self._read_json()
                        session = payload.get("session", payload)
                        record = hub.sessions.put(session, member["member"])
                        hub.tokens.record_upload(self._bearer())
                        self._send(201, {"ok": True, "record": record})
                        return
                    if path == "/v1/admin/tokens":
                        if not self._admin():
                            self._send(403, {"ok": False, "error": "admin token required"})
                            return
                        payload = self._read_json()
                        token = hub.tokens.create(
                            str(payload.get("member", "")), str(payload.get("note", ""))
                        )
                        self._send(201, {"ok": True, "token": token})
                        return
                    self._send(404, {"ok": False, "error": "not found"})
                except (ValueError, json.JSONDecodeError) as exc:
                    self._send(400, {"ok": False, "error": str(exc)})

            def do_DELETE(self):  # noqa: N802 — stdlib api
                path = urlparse(self.path).path
                if path.startswith("/v1/sessions/"):
                    member = self._member()
                    session_id = path.rsplit("/", 1)[-1]
                    meta = hub.sessions.meta(session_id)
                    owner = member and meta and meta.get("member") == member["member"]
                    if not (owner or self._admin()):
                        self._send(403, {"ok": False, "error": "only the owner or an admin may delete"})
                        return
                    if hub.sessions.delete(session_id):
                        self._send(200, {"ok": True, "deleted": session_id})
                    else:
                        self._send(404, {"ok": False, "error": "session not found"})
                    return
                if path.startswith("/v1/admin/tokens/"):
                    if not self._admin():
                        self._send(403, {"ok": False, "error": "admin token required"})
                        return
                    member_name = path.rsplit("/", 1)[-1]
                    if hub.tokens.revoke(member_name):
                        self._send(200, {"ok": True, "revoked": member_name})
                    else:
                        self._send(404, {"ok": False, "error": "member not found"})
                    return
                self._send(404, {"ok": False, "error": "not found"})

        self._server = ThreadingHTTPServer((host, port), Handler)
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self._thread = threading.Thread(target=self._server.serve_forever, name="hub", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)


def render_console() -> str:
    return """<!doctype html><html><head><meta charset="utf-8"><title>Emotiv Companion Hub</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font-family:ui-monospace,monospace;background:#0d1117;color:#e6edf3;margin:0;padding:24px;max-width:900px;margin-inline:auto}
h1{font-size:18px}h2{font-size:12px;text-transform:uppercase;letter-spacing:.12em;color:#8b949e}
input{padding:9px;border-radius:8px;border:1px solid #30363d;background:#161b22;color:#e6edf3;width:100%;margin-bottom:8px}
.row{display:flex;justify-content:space-between;padding:10px 12px;border:1px solid #21262d;border-radius:10px;margin-bottom:6px;font-size:12.5px}
.mut{color:#8b949e;font-size:11px}a{color:#7d8590}
</style></head><body>
<h1>Emotiv Companion Hub — lab session archive</h1>
<p class="mut">live companion app at <a href="/companion">/companion</a> — installable on phones, works anywhere</p>
<h2>Pair with a member token</h2>
<input id="tok" placeholder="oeh_… member token">
<div id="rows"></div>
<script>
const rows = document.getElementById('rows');
const tok = document.getElementById('tok');
tok.value = sessionStorage.getItem('hub_token') || '';
async function load() {
  sessionStorage.setItem('hub_token', tok.value);
  const res = await fetch('/v1/sessions', {headers: {Authorization: 'Bearer ' + tok.value}});
  if (!res.ok) { rows.innerHTML = '<p class="mut">enter a valid member token</p>'; return; }
  const data = await res.json();
  rows.innerHTML = (data.sessions || []).map(s =>
    '<div class="row"><span>' + (s.experiment || 'session') + ' · ' + (s.participant || '—') +
    '</span><span class="mut">' + s.member + ' · ' + Math.round(s.elapsed_seconds) + 's · ' +
    new Date(s.uploaded * 1000).toISOString().slice(0, 10) + '</span></div>').join('')
    || '<p class="mut">no sessions archived yet</p>';
}
tok.addEventListener('input', load);
load();
</script></body></html>"""


def render_admin() -> str:
    return """<!doctype html><html><head><meta charset="utf-8"><title>Hub admin</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font-family:ui-monospace,monospace;background:#0d1117;color:#e6edf3;margin:0;padding:24px;max-width:760px;margin-inline:auto}
h1{font-size:18px}h2{font-size:12px;text-transform:uppercase;letter-spacing:.12em;color:#8b949e}
input{padding:9px;border-radius:8px;border:1px solid #30363d;background:#161b22;color:#e6edf3;width:100%;margin-bottom:8px}
button{padding:9px 14px;border-radius:8px;border:1px solid #30363d;background:#21262d;color:#e6edf3;cursor:pointer}
.row{display:flex;justify-content:space-between;padding:10px 12px;border:1px solid #21262d;border-radius:10px;margin-bottom:6px;font-size:12.5px}
.mut{color:#8b949e;font-size:11px}.minted{word-break:break-all;color:#4ade80;font-size:11.5px;margin:8px 0}
</style></head><body>
<h1>Hub admin — token management</h1>
<h2>Admin token</h2>
<input id="adm" placeholder="admin token">
<h2>Mint member token</h2>
<input id="name" placeholder="member name — e.g. researcher-anna"><button onclick="mint()">Mint token</button>
<div class="minted" id="minted"></div>
<h2>Members</h2>
<div id="rows"></div>
<script>
const adm = document.getElementById('adm');
adm.value = sessionStorage.getItem('hub_admin') || '';
function H() { sessionStorage.setItem('hub_admin', adm.value); return {Authorization: 'Bearer ' + adm.value, 'Content-Type': 'application/json'}; }
async function load() {
  const res = await fetch('/v1/admin/tokens', {headers: H()});
  const rows = document.getElementById('rows');
  if (!res.ok) { rows.innerHTML = '<p class="mut">enter the admin token</p>'; return; }
  const data = await res.json();
  rows.innerHTML = (data.members || []).map(m =>
    '<div class="row"><span>' + m.member + '</span><span class="mut">' + m.uploads + ' uploads · ' +
    '<a href="#" onclick="revoke(\\'' + m.member + '\\');return false">revoke</a></span></div>').join('')
    || '<p class="mut">no member tokens yet</p>';
}
async function mint() {
  const res = await fetch('/v1/admin/tokens', {method: 'POST', headers: H(),
    body: JSON.stringify({member: document.getElementById('name').value})});
  const data = await res.json();
  document.getElementById('minted').textContent = data.token
    ? 'minted — copy now, it is never shown again: ' + data.token : (data.error || 'failed');
  load();
}
async function revoke(member) {
  await fetch('/v1/admin/tokens/' + member, {method: 'DELETE', headers: H()});
  load();
}
adm.addEventListener('input', load);
load();
</script></body></html>"""


def main() -> None:  # pragma: no cover — container entrypoint
    import sys

    data_dir = os.environ.get("HUB_DATA_DIR", "/data")
    port = int(os.environ.get("HUB_PORT", "8770"))
    if not os.environ.get("HUB_ADMIN_TOKEN"):
        print("HUB_ADMIN_TOKEN is required", file=sys.stderr)
        sys.exit(1)
    server = HubServer(data_dir, port=port)
    print(f"openemotiv-hub listening on :{port}, data at {data_dir}")
    try:
        server._server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":  # pragma: no cover
    main()
