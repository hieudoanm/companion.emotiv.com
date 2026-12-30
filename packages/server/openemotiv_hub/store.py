"""Token and session stores for the self-hosted hub.

Design principles mirror the desktop: everything is plain JSON on disk,
inspectable and backup-friendly; tokens are compared in constant time; the
admin token arrives through the environment, never through a data file.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path


def _now() -> float:
    return time.time()


class TokenStore:
    """Lab member tokens — the self-hosted answer to lab token pooling.

    Each token belongs to a member name within the lab; uploading sessions
    attributes them to the token owner. Revoking a token ends that member's
    access without touching anyone else's. Token hashes (not raw tokens)
    are stored on disk, so a stolen data directory does not leak credentials.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict:
        if not self.path.exists():
            return {"tokens": []}
        try:
            return json.loads(self.path.read_text())
        except json.JSONDecodeError:
            return {"tokens": []}

    def _save(self, payload: dict) -> None:
        self.path.write_text(json.dumps(payload, indent=2) + "\n")

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def create(self, member: str, note: str = "") -> str:
        """Mint a new member token; the raw token is returned exactly once."""
        member = member.strip()
        if not member:
            raise ValueError("member name cannot be empty")
        token = "oeh_" + secrets.token_urlsafe(24)
        payload = self._load()
        payload["tokens"].append(
            {
                "hash": self._hash(token),
                "member": member,
                "note": note,
                "created": _now(),
                "uploads": 0,
            }
        )
        self._save(payload)
        return token

    def resolve(self, token: str) -> dict | None:
        """Constant-time token lookup — returns the member record or None."""
        if not token:
            return None
        digest = self._hash(token)
        for record in self._load()["tokens"]:
            if hmac.compare_digest(record["hash"], digest):
                return record
        return None

    def record_upload(self, token: str) -> None:
        digest = self._hash(token)
        payload = self._load()
        for record in payload["tokens"]:
            if hmac.compare_digest(record["hash"], digest):
                record["uploads"] = record.get("uploads", 0) + 1
        self._save(payload)

    def revoke(self, member: str) -> bool:
        payload = self._load()
        before = len(payload["tokens"])
        payload["tokens"] = [t for t in payload["tokens"] if t["member"] != member]
        self._save(payload)
        return len(payload["tokens"]) != before

    def members(self) -> list[dict]:
        """Admin-facing member listing — never exposes hashes."""
        return [
            {
                "member": t["member"],
                "note": t.get("note", ""),
                "created": t["created"],
                "uploads": t.get("uploads", 0),
            }
            for t in self._load()["tokens"]
        ]


class SessionStore:
    """Content-addressed team session archive.

    Sessions are stored by content hash — identical uploads deduplicate,
    corruption is detectable, and the archive is trivially backup-able.
    """

    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def put(self, payload: dict, member: str) -> dict:
        if not isinstance(payload, dict) or "metrics" not in payload:
            raise ValueError("session payload must be an export object with metrics")
        body = json.dumps(payload, sort_keys=True).encode()
        digest = hashlib.sha256(body).hexdigest()[:16]
        created = payload.get("exported_at") or _now()
        record = {
            "id": digest,
            "member": member,
            "uploaded": _now(),
            "exported_at": created,
            "experiment": str(payload.get("experiment", "")),
            "participant": str(payload.get("participant", "")),
            "elapsed_seconds": float(payload.get("elapsed_seconds", 0.0) or 0.0),
            "size": len(body),
        }
        target = self.directory / f"{digest}.json"
        if not target.exists():
            target.write_bytes(json.dumps(payload).encode())
        meta = self.directory / f"{digest}.meta.json"
        meta.write_text(json.dumps(record, indent=2) + "\n")
        return record

    def list(self) -> list[dict]:
        records = []
        for meta in sorted(self.directory.glob("*.meta.json")):
            try:
                records.append(json.loads(meta.read_text()))
            except json.JSONDecodeError:
                continue
        return sorted(records, key=lambda r: r.get("uploaded", 0), reverse=True)

    def get(self, session_id: str) -> dict | None:
        if not session_id.isalnum() or len(session_id) > 64:
            return None
        target = self.directory / f"{session_id}.json"
        if not target.exists():
            return None
        try:
            return json.loads(target.read_text())
        except json.JSONDecodeError:
            return None

    def delete(self, session_id: str) -> bool:
        if not session_id.isalnum() or len(session_id) > 64:
            return False
        removed = False
        for suffix in (".json", ".meta.json"):
            target = self.directory / f"{session_id}{suffix}"
            if target.exists():
                target.unlink()
                removed = True
        return removed

    def meta(self, session_id: str) -> dict | None:
        target = self.directory / f"{session_id}.meta.json"
        if not target.exists():
            return None
        try:
            return json.loads(target.read_text())
        except json.JSONDecodeError:
            return None
