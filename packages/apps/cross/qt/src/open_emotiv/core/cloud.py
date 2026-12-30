"""Local-first, user-controlled session storage and folder synchronization.

This is the open counterpart to a hosted EEG cloud: recordings are indexed in a
portable folder that can be replicated through Syncthing, iCloud Drive, Dropbox,
a lab file server, or any user-controlled backend. Emotiv Companion never requires a
cloud account or uploads neural data.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path


def default_cloud_dir() -> Path:
    return Path.home() / "Documents" / "open-emotiv" / "cloud"


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class LocalCloudStore:
    """Content-hashed session archive with a small JSON index."""

    def __init__(self, root: str | Path | None = None) -> None:
        self.root = Path(root) if root is not None else default_cloud_dir()
        self.sessions_root = self.root / "sessions"
        self.sessions_root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.json"

    def _read_index(self) -> dict:
        if not self.index_path.exists():
            return {"version": 1, "sessions": {}}
        try:
            return json.loads(self.index_path.read_text())
        except json.JSONDecodeError:
            return {"version": 1, "sessions": {}}

    def _write_index(self, index: dict) -> None:
        tmp = self.index_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")
        tmp.replace(self.index_path)

    def publish(self, paths: list[str | Path], session_id: str | None = None) -> dict:
        files = [Path(path) for path in paths]
        missing = [str(path) for path in files if not path.is_file()]
        if missing:
            raise FileNotFoundError("cannot publish missing files: " + ", ".join(missing))
        if not files:
            raise ValueError("at least one exported file is required")
        session_id = session_id or files[0].stem
        destination = self.sessions_root / session_id
        destination.mkdir(parents=True, exist_ok=True)
        entries = []
        for source in files:
            target = destination / source.name
            shutil.copy2(source, target)
            entries.append(
                {
                    "file": source.name,
                    "bytes": target.stat().st_size,
                    "sha256": sha256_file(target),
                }
            )
        index = self._read_index()
        index.setdefault("sessions", {})[session_id] = {
            "updated": round(time.time(), 3),
            "files": entries,
        }
        self._write_index(index)
        return {"session_id": session_id, "path": str(destination), "files": entries}

    def sessions(self) -> dict:
        return self._read_index().get("sessions", {})

    def verify(self, session_id: str) -> bool:
        session = self.sessions().get(session_id)
        if not session:
            return False
        root = self.sessions_root / session_id
        return all(
            (root / row["file"]).is_file() and sha256_file(root / row["file"]) == row["sha256"]
            for row in session.get("files", [])
        )

    def sync_to(self, remote_root: str | Path) -> Path:
        """Replicate and merge the archive into another folder or sync backend."""
        remote = Path(remote_root)
        remote.mkdir(parents=True, exist_ok=True)
        shutil.copytree(self.sessions_root, remote / "sessions", dirs_exist_ok=True)
        remote_store = LocalCloudStore(remote)
        merged = remote_store._read_index()
        merged.setdefault("sessions", {}).update(self.sessions())
        remote_store._write_index(merged)
        return remote
