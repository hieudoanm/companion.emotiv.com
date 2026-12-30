"""Client for a self-hosted Emotiv Companion Hub team server.

Local-first does not mean alone: the hub is infrastructure you own, and
publishing to it is an explicit, per-session action — never automatic.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path


class HubError(RuntimeError):
    pass


class HubClient:
    def __init__(self, base_url: str, token: str, timeout: float = 10.0) -> None:
        base = base_url.strip().rstrip("/")
        if not base.startswith(("http://", "https://")):
            raise HubError("hub url must start with http:// or https://")
        if not token.strip():
            raise HubError("a member token is required")
        self.base_url = base
        self.token = token.strip()
        self.timeout = timeout

    def _request(self, path: str, method: str = "GET", payload: dict | None = None) -> dict:
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            try:
                detail = json.loads(exc.read()).get("error", str(exc))
            except (json.JSONDecodeError, UnicodeDecodeError):
                detail = str(exc)
            raise HubError(f"hub returned {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise HubError(f"hub unreachable: {exc.reason}") from exc

    def health(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=self.timeout) as resp:
                return json.loads(resp.read()).get("service") == "openemotiv-hub"
        except (urllib.error.URLError, json.JSONDecodeError, OSError):
            return False

    def publish_session(self, export_json: str | Path) -> dict:
        """Upload one session export file; returns the hub archive record."""
        path = Path(export_json)
        try:
            payload = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            raise HubError(f"cannot read export file: {exc}") from exc
        result = self._request("/v1/sessions", method="POST", payload=payload)
        return result.get("record", {})

    def list_sessions(self) -> list[dict]:
        return self._request("/v1/sessions").get("sessions", [])

    def publish_live(self, status: dict, metrics: dict, events: list[dict]) -> None:
        """Publish one live snapshot — the hub relays it to companions anywhere."""
        self._request(
            "/v1/relay/publish",
            method="POST",
            payload={"status": status, "metrics": metrics, "events": events},
        )

    def drain_relay_commands(self) -> list[dict]:
        """Drain companion commands queued for this member on the hub."""
        return self._request("/v1/relay/commands").get("commands", [])


def hub_settings_path() -> Path:
    return Path.home() / "Documents" / "open-emotiv" / "settings.json"


def load_hub_config() -> dict:
    path = hub_settings_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text()).get("hub", {})
    except json.JSONDecodeError:
        return {}


def save_hub_config(url: str, token: str, live: bool = False) -> None:
    path = hub_settings_path()
    payload = {}
    if path.exists():
        try:
            payload = json.loads(path.read_text())
        except json.JSONDecodeError:
            payload = {}
    payload["hub"] = {"url": url.strip(), "token": token.strip(), "live": bool(live)}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")
