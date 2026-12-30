"""Live relay worker — publishes snapshots to the hub, drains commands back.

The hub is the rendezvous that frees the companion from the LAN: the desktop
pushes the same snapshot the local API serves, companions anywhere read it,
and their commands (start/stop/marker) flow back through the same queue the
LAN API uses — so relayed control is exactly as safe as local control, with
the GUI thread remaining the only writer of session state.

Networking never happens on the GUI thread: the controller hands snapshots
in through `update_snapshot` and the worker thread does all blocking I/O.
Publishing is best-effort — a hub outage must never disturb a recording.
"""

from __future__ import annotations

import threading
from queue import Queue


class HubRelay:
    """Background publisher/command-poller for one configured hub."""

    # hub command actions → the queue vocabulary the controller already drains
    ACTION_MAP = {
        "start": "session/start",
        "stop": "session/stop",
        "marker": "marker",
    }

    def __init__(self, client, command_queue: Queue, interval: float = 2.0) -> None:
        self._client = client
        self._commands = command_queue
        self.interval = interval
        self._snapshot: tuple[dict, dict, list] | None = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_error = ""
        self.publishes = 0  # observable heartbeat for diagnostics and tests

    def update_snapshot(self, status: dict, metrics: dict, events: list[dict]) -> None:
        """Hand in the latest snapshot — cheap, safe to call every GUI tick."""
        with self._lock:
            self._snapshot = (dict(status), dict(metrics), list(events))

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="hub-relay", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._thread = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def cycle(self) -> None:
        """One publish+drain round — separated from the loop for direct testing."""
        with self._lock:
            snapshot = self._snapshot
        if snapshot is not None:
            status, metrics, events = snapshot
            try:
                self._client.publish_live(status, metrics, events)
                self.publishes += 1
                self.last_error = ""
            except Exception as exc:  # best-effort: never crash a recording over telemetry
                self.last_error = str(exc)
        try:
            commands = self._client.drain_relay_commands()
        except Exception as exc:
            self.last_error = str(exc)
            return
        for command in commands:
            action = self.ACTION_MAP.get(str(command.get("action", "")))
            if action is None:
                continue
            payload = {"label": command.get("label", "")} if action == "marker" else {}
            self._commands.put((action, payload))

    def _run(self) -> None:
        while not self._stop.is_set():
            self.cycle()
            self._stop.wait(self.interval)
