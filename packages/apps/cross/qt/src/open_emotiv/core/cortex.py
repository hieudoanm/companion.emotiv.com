"""Emotiv Cortex API v2 client — live hardware acquisition.

The client speaks JSON-RPC over a WebSocket to the local Cortex service
(ws://127.0.0.1:6868) which ships with EMOTIV Launcher. The transport is
injectable so the protocol state machine can be tested without hardware.
"""

from __future__ import annotations

import json
import os
import queue
import ssl
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from enum import StrEnum

import numpy as np

from open_emotiv.core.stream import CHANNELS, StreamConfig

CORTEX_URL = "wss://127.0.0.1:6868"


class CortexState(StrEnum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    WAITING_ACCESS = "waiting_access"
    NO_HEADSET = "no_headset"
    READY = "ready"
    STREAMING = "streaming"
    ERROR = "error"


@dataclass
class CortexCredentials:
    client_id: str
    client_secret: str

    @classmethod
    def from_environment(cls) -> CortexCredentials | None:
        client_id = os.environ.get("EMOTIV_CLIENT_ID", "").strip()
        client_secret = os.environ.get("EMOTIV_CLIENT_SECRET", "").strip()
        if client_id and client_secret:
            return cls(client_id, client_secret)
        return None


@dataclass
class HeadsetStatus:
    headset_id: str = ""
    connected: bool = False
    contact_quality: dict[str, float] = field(default_factory=dict)
    battery: float | None = None


class WebSocketTransport:
    """Blocking websocket-client transport used in production."""

    def __init__(self, url: str = CORTEX_URL, timeout: float = 10.0) -> None:
        self.url = url
        self.timeout = timeout
        self.ws = None

    def open(self) -> None:
        import websocket

        self.ws = websocket.create_connection(
            self.url,
            timeout=self.timeout,
            sslopt={"cert_reqs": ssl.CERT_NONE},
        )

    def send(self, message: str) -> None:
        assert self.ws is not None
        self.ws.send(message)

    def receive(self, timeout: float) -> str | None:
        assert self.ws is not None
        self.ws.settimeout(timeout)
        try:
            return self.ws.recv()
        except Exception:
            return None

    def close(self) -> None:
        if self.ws is not None:
            try:
                self.ws.close()
            finally:
                self.ws = None


class CortexClient:
    """Synchronous JSON-RPC protocol state machine for Emotiv Cortex."""

    def __init__(
        self,
        credentials: CortexCredentials,
        transport=None,
        debit_limit: int = 100,
    ) -> None:
        self.credentials = credentials
        self.transport = transport or WebSocketTransport()
        self.debit_limit = debit_limit
        self.state = CortexState.DISCONNECTED
        self.error = ""
        self.headset = HeadsetStatus()
        self.auth_token = ""
        self.session_id = ""
        self.stream_id = ""
        self._next_id = 1
        self._eeg_queue: queue.Queue[dict] = queue.Queue(maxsize=512)
        self._motion_queue: queue.Queue[dict] = queue.Queue(maxsize=512)
        self._listener: threading.Thread | None = None
        self._stop = threading.Event()
        self.contact_quality: dict[str, float] = {}
        self.overall_quality = 0.0

    # -- protocol primitives -------------------------------------------------

    def _call(self, method: str, params: dict, timeout: float = 8.0) -> dict:
        request_id = self._next_id
        self._next_id += 1
        self.transport.send(
            json.dumps({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        )
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            raw = self.transport.receive(timeout=max(0.1, deadline - time.monotonic()))
            if raw is None:
                continue
            message = json.loads(raw)
            if "id" in message and message["id"] == request_id:
                if "error" in message:
                    raise CortexError(f"{method}: {message['error']}")
                return message.get("result", {})
            self._handle_async(message)
        raise CortexError(f"{method}: timed out waiting for response")

    def _handle_async(self, message: dict) -> None:
        """Route unsolicited stream events arriving during synchronous calls."""
        if "sid" in message and "eeg" in message:
            try:
                self._eeg_queue.put_nowait(message)
            except queue.Full:
                pass
        elif "sid" in message and "mot" in message:
            try:
                self._motion_queue.put_nowait(message)
            except queue.Full:
                pass
        elif "sid" in message and "dev" in message:
            self._parse_dev(message["dev"])

    # -- lifecycle -----------------------------------------------------------

    def connect(self, timeout: float = 30.0) -> None:
        self.state = CortexState.CONNECTING
        try:
            self.transport.open()
            self._call("getCortexInfo", {})
            result = self._call(
                "requestAccess",
                {
                    "clientId": self.credentials.client_id,
                    "clientSecret": self.credentials.client_secret,
                },
            )
            if not result.get("accessGranted", False):
                self.state = CortexState.WAITING_ACCESS
                raise CortexError("Access not granted — approve the application in EMOTIV Launcher")
            auth = self._call(
                "authorize",
                {
                    "clientId": self.credentials.client_id,
                    "clientSecret": self.credentials.client_secret,
                    "debit": self.debit_limit,
                },
            )
            self.auth_token = auth["cortexToken"]
            headsets = self._scan_headsets(timeout)
            if not headsets:
                self.state = CortexState.NO_HEADSET
                raise CortexError("No Emotiv headset found — power on and pair the device")
            self.headset.headset_id = headsets[0]["id"]
            self.headset.connected = True
            self._call(
                "controlDevice",
                {
                    "command": "connect",
                    "headset": self.headset.headset_id,
                    "mappings": {},
                },
            )
            session = self._call(
                "createSession",
                {
                    "cortexToken": self.auth_token,
                    "headset": self.headset.headset_id,
                    "status": "active",
                },
            )
            self.session_id = session["id"]
            self.state = CortexState.READY
        except CortexError:
            raise
        except Exception as exc:
            self.state = CortexState.ERROR
            self.error = str(exc)
            raise CortexError(f"Cortex connection failed: {exc}") from exc

    def _scan_headsets(self, timeout: float) -> list[dict]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            result = self._call("queryHeadsets", {})
            headsets = result.get("headsets", [])
            if headsets:
                return headsets
            time.sleep(1.0)
        return []

    def start_streaming(self) -> None:
        if self.state != CortexState.READY:
            raise CortexError("connect() must succeed before streaming")
        result = self._call(
            "subscribe",
            {
                "cortexToken": self.auth_token,
                "session": self.session_id,
                "streams": ["eeg", "dev", "mot"],
            },
        )
        streams = result.get("success", [])
        if not any(s.get("streamName") == "eeg" for s in streams):
            raise CortexError(f"EEG subscription failed: {result.get('failure', result)}")
        self.state = CortexState.STREAMING
        self._stop.clear()
        self._listener = threading.Thread(target=self._listen_loop, daemon=True)
        self._listener.start()

    def _listen_loop(self) -> None:
        while not self._stop.is_set():
            try:
                raw = self.transport.receive(timeout=1.0)
            except Exception:
                break
            if raw is None:
                continue
            try:
                message = json.loads(raw)
            except json.JSONDecodeError:
                continue
            self._handle_async(message)

    def _parse_dev(self, dev: list) -> None:
        # dev stream rows: [battery, signal, contact-quality-per-channel ...]
        # Contact quality ordering is firmware-specific; we keep the numeric vector.
        try:
            self.headset.battery = float(dev[0]) if dev and dev[0] is not None else None
            qualities = [float(v) for v in dev[2:] if isinstance(v, int | float)]
            if qualities:
                names = CHANNELS[: len(qualities)]
                self.contact_quality = dict(zip(names, qualities, strict=False))
                good = sum(1 for q in qualities if q >= 2.0)
                self.overall_quality = round(100.0 * good / len(qualities), 1)
        except (TypeError, ValueError, IndexError):
            pass

    def read_eeg_rows(self, max_rows: int = 64) -> list[list[float]]:
        """Drain buffered EEG rows; each row contains channel values in montage order."""
        rows: list[list[float]] = []
        while len(rows) < max_rows:
            try:
                message = self._eeg_queue.get_nowait()
            except queue.Empty:
                break
            values = message.get("eeg", [])
            # Cortex EPOC frames carry metadata columns after the channel values.
            rows.append([float(v) for v in values[: len(CHANNELS)]])
        return rows

    def read_motion_rows(self, max_rows: int = 64) -> list[dict]:
        """Drain buffered IMU rows: `{time, values}` per headset motion frame.

        Column ordering is firmware-specific (typically accelerometer x/y/z
        followed by gyroscope x/y/z plus a counter or magnetometer block), so
        rows are exported as raw numeric vectors with per-row Cortex timestamps.
        Headsets without an IMU simply never produce rows.
        """
        rows: list[dict] = []
        while len(rows) < max_rows:
            try:
                message = self._motion_queue.get_nowait()
            except queue.Empty:
                break
            values = [float(v) for v in message.get("mot", []) if isinstance(v, int | float)]
            if values:
                rows.append({"time": float(message.get("time", 0.0)), "values": values})
        return rows

    def stop(self) -> None:
        self._stop.set()
        if self.state in {CortexState.STREAMING, CortexState.READY} and self.session_id:
            try:
                self._call(
                    "updateSession",
                    {"cortexToken": self.auth_token, "session": self.session_id, "status": "close"},
                    timeout=3.0,
                )
            except Exception:
                pass  # shutdown must tolerate a dead transport
        self.transport.close()
        self.state = CortexState.DISCONNECTED


class CortexError(RuntimeError):
    pass


class CortexStream:
    """Acquisition-source adapter matching the SyntheticEEG/RecordedEEG interface."""

    def __init__(
        self, config: StreamConfig | None = None, client: CortexClient | None = None
    ) -> None:
        self.config = config or StreamConfig()
        if client is not None:
            self.client = client
        else:
            credentials = CortexCredentials.from_environment()
            if credentials is None:
                raise CortexError(
                    "Set EMOTIV_CLIENT_ID and EMOTIV_CLIENT_SECRET to use live hardware"
                )
            self.client = CortexClient(credentials)
        self._pending: deque[list[float]] = deque()

    def connect(self) -> None:
        self.client.connect()
        self.client.start_streaming()

    @property
    def status(self) -> str:
        return self.client.state.value

    @property
    def contact_quality(self) -> dict[str, float]:
        return self.client.contact_quality

    def read(self) -> np.ndarray:
        rows = self.client.read_eeg_rows()
        for row in rows:
            self._pending.append(row)
        count = self.config.chunk_size
        chunk: list[list[float]] = []
        while self._pending and len(chunk) < count:
            chunk.append(self._pending.popleft())
        missing = count - len(chunk)
        if missing:
            if chunk:
                chunk.extend([chunk[-1]] * missing)
            else:
                chunk.extend([[0.0] * len(CHANNELS)] * count)
        return np.asarray(chunk, dtype=np.float32)

    def read_motion_rows(self) -> list[dict]:
        return self.client.read_motion_rows()

    def close(self) -> None:
        self.client.stop()
