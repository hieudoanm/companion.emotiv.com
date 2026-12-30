"""Localhost JSON API for external applications and research automation.

The API is deliberately local-first: it binds to loopback by default, uses no
cloud account, and requires a bearer token whenever a non-loopback bind or a
token is configured. Commands are queued rather than executed in the HTTP worker
so the Qt GUI thread remains the only writer of session state.
"""

from __future__ import annotations

import json
import queue
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

JsonProvider = Callable[[], dict]
EventsProvider = Callable[[int], list[dict]]


def _load_pwa_assets() -> dict:
    """Installable-shell assets shared with the hub relay's copies."""
    from pathlib import Path

    from open_emotiv.core.mobile import MANIFEST_JSON, SERVICE_WORKER_JS

    icon_path = Path(__file__).with_name("mobile_icon.png")
    icon = icon_path.read_bytes() if icon_path.exists() else b""
    return {
        "/manifest.webmanifest": (MANIFEST_JSON, "application/manifest+json"),
        "/sw.js": (SERVICE_WORKER_JS, "application/javascript"),
        "/icon.png": (icon, "image/png"),
    }


PWA_ASSETS: dict = {}


class _HTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class EmotivCompanionApiServer:
    """Small threaded HTTP server exposing session state and queued commands."""

    def __init__(
        self,
        status_provider: JsonProvider,
        metrics_provider: JsonProvider,
        events_provider: EventsProvider,
        command_queue: queue.Queue | None = None,
        annotations_provider: Callable[[], list[dict]] | None = None,
        host: str = "127.0.0.1",
        port: int = 8765,
        token: str | None = None,
        mobile_page: str | None = None,
    ) -> None:
        if host not in {"127.0.0.1", "localhost", "::1"} and not token:
            raise ValueError("a bearer token is required for non-loopback API binds")
        self.status_provider = status_provider
        self.metrics_provider = metrics_provider
        self.events_provider = events_provider
        self.command_queue = command_queue
        self.annotations_provider = annotations_provider
        self.host = host
        self.token = token
        self.mobile_page = mobile_page
        if not PWA_ASSETS:
            PWA_ASSETS.update(_load_pwa_assets())
        api = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "EmotivCompanionAPI/0.1"
            protocol_version = "HTTP/1.1"

            def log_message(self, _format, *args):  # noqa: A002 - stdlib signature
                return

            def _authorized(self) -> bool:
                if not api.token:
                    return True
                return self.headers.get("Authorization") == f"Bearer {api.token}"

            def _send(self, status: int, payload: dict) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def _read_json(self) -> dict:
                length = int(self.headers.get("Content-Length", "0") or 0)
                if length > 65536:
                    raise ValueError("request body too large")
                if length == 0:
                    return {}
                return json.loads(self.rfile.read(length).decode("utf-8"))

            def _command(self, action: str, payload: dict) -> None:
                if api.command_queue is None:
                    self._send(503, {"ok": False, "error": "command queue unavailable"})
                    return
                api.command_queue.put((action, payload))
                self._send(202, {"ok": True, "queued": action})

            def _send_html(self, html: str) -> None:
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):  # noqa: N802 - stdlib API
                parsed = urlparse(self.path)
                # The mobile companion page is static and carries no data — it is
                # served unauthenticated so the browser can load it before the
                # pairing token (carried in the URL fragment, never sent to the
                # server) authorizes the data endpoints.
                if parsed.path in {"/", "/mobile"} and api.mobile_page is not None:
                    self._send_html(api.mobile_page)
                    return
                # PWA shell assets are static like the page itself — the
                # service worker must be fetchable before pairing completes.
                if parsed.path in PWA_ASSETS:
                    content, content_type = PWA_ASSETS[parsed.path]
                    body = content if isinstance(content, bytes) else content.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if not self._authorized():
                    self._send(401, {"ok": False, "error": "unauthorized"})
                    return
                try:
                    if parsed.path == "/health":
                        self._send(200, {"ok": True, "service": "companion.emotiv.com"})
                    elif parsed.path == "/v1/status":
                        self._send(200, {"ok": True, "status": api.status_provider()})
                    elif parsed.path == "/v1/metrics/latest":
                        self._send(200, {"ok": True, "metrics": api.metrics_provider()})
                    elif parsed.path == "/v1/events":
                        raw_limit = parse_qs(parsed.query).get("limit", ["100"])[0]
                        limit = max(1, min(1000, int(raw_limit)))
                        self._send(200, {"ok": True, "events": api.events_provider(limit)})
                    elif parsed.path == "/v1/annotations":
                        if api.annotations_provider is None:
                            self._send(503, {"ok": False, "error": "annotations unavailable"})
                        else:
                            self._send(200, {"ok": True, "annotations": api.annotations_provider()})
                    else:
                        self._send(404, {"ok": False, "error": "not found"})
                except Exception as exc:  # defensive boundary for embedders
                    self._send(500, {"ok": False, "error": str(exc)})

            def do_POST(self):  # noqa: N802 - stdlib API
                if not self._authorized():
                    self._send(401, {"ok": False, "error": "unauthorized"})
                    return
                try:
                    payload = self._read_json()
                    if urlparse(self.path).path == "/v1/markers":
                        self._command("marker", payload)
                    elif urlparse(self.path).path == "/v1/session/start":
                        self._command("session/start", payload)
                    elif urlparse(self.path).path == "/v1/session/stop":
                        self._command("session/stop", payload)
                    elif urlparse(self.path).path == "/v1/annotations":
                        self._command("annotation", payload)
                    else:
                        self._send(404, {"ok": False, "error": "not found"})
                except (ValueError, json.JSONDecodeError) as exc:
                    self._send(400, {"ok": False, "error": str(exc)})

            def do_DELETE(self):  # noqa: N802 - stdlib API
                if not self._authorized():
                    self._send(401, {"ok": False, "error": "unauthorized"})
                    return
                parsed = urlparse(self.path)
                if parsed.path.startswith("/v1/annotations/"):
                    index_text = parsed.path.rsplit("/", 1)[-1]
                    if not index_text.isdigit():
                        self._send(
                            400, {"ok": False, "error": "annotation index must be an integer"}
                        )
                        return
                    self._command("annotation/remove", {"index": int(index_text)})
                else:
                    self._send(404, {"ok": False, "error": "not found"})

        self._server = _HTTPServer((host, port), Handler)
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="open-emotiv-api",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        if self.running:
            self._server.shutdown()
        self._server.server_close()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2)
