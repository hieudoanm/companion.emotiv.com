"""Deep coverage for the Cortex client: transports, errors, listener, adapter."""

import json
import sys
import types

import numpy as np
import pytest

from emotive_eeg_desktop.core.cortex import (
    CortexClient,
    CortexCredentials,
    CortexError,
    CortexState,
    CortexStream,
    WebSocketTransport,
)
from emotive_eeg_desktop.core.stream import CHANNELS


class FakeTransport:
    def __init__(self, access_granted=True, headsets=None, subscribe_success=True, responses=None):
        self.access_granted = access_granted
        self.headsets = headsets if headsets is not None else [{"id": "EPOC-1"}]
        self.subscribe_success = subscribe_success
        self.sent = []
        self.inbox = []
        self.opened = False
        self.closed = False
        self.fail_on_receive = False

    def open(self):
        self.opened = True

    def close(self):
        self.closed = True

    def send(self, message):
        request = json.loads(message)
        self.sent.append(request)
        self.inbox.append(
            json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": self._result_for(request)})
        )

    def inject(self, message):
        self.inbox.insert(0, json.dumps(message))

    def receive(self, timeout):
        if self.fail_on_receive:
            raise ConnectionError("socket died")
        if self.inbox:
            return self.inbox.pop(0)
        return None

    def _result_for(self, request):
        method = request["method"]
        mapping = {
            "getCortexInfo": {"version": "2.0"},
            "requestAccess": {"accessGranted": self.access_granted},
            "authorize": {"cortexToken": "tok"},
            "queryHeadsets": {"headsets": self.headsets},
            "controlDevice": {},
            "createSession": {"id": "s1"},
            "updateSession": {"status": "closed"},
        }
        if method == "subscribe":
            if self.subscribe_success:
                return {"success": [{"streamName": "eeg"}], "failure": []}
            return {"success": [], "failure": [{"streamName": "eeg"}]}
        return mapping.get(method, {})


def creds():
    return CortexCredentials("id", "secret")


def test_credentials_from_environment(monkeypatch):
    monkeypatch.delenv("EMOTIV_CLIENT_ID", raising=False)
    monkeypatch.delenv("EMOTIV_CLIENT_SECRET", raising=False)
    assert CortexCredentials.from_environment() is None
    monkeypatch.setenv("EMOTIV_CLIENT_ID", "abc")
    assert CortexCredentials.from_environment() is None  # both required
    monkeypatch.setenv("EMOTIV_CLIENT_SECRET", "def")
    creds_env = CortexCredentials.from_environment()
    assert creds_env.client_id == "abc"
    assert creds_env.client_secret == "def"


def test_websocket_transport_uses_websocket_client(monkeypatch):
    created = {}

    class FakeWS:
        def send(self, msg):
            created["sent"] = msg

        def recv(self):
            return "pong"

        def settimeout(self, timeout):
            created["timeout"] = timeout

        def close(self):
            created["closed"] = True

    fake_module = types.ModuleType("websocket")

    def fake_create(url, timeout, sslopt):
        created["url"] = url
        created["ssl"] = sslopt
        return FakeWS()

    fake_module.create_connection = fake_create
    monkeypatch.setitem(sys.modules, "websocket", fake_module)
    transport = WebSocketTransport("wss://example", timeout=3.0)
    transport.open()
    assert created["url"] == "wss://example"
    transport.send("hello")
    assert created["sent"] == "hello"
    assert transport.receive(1.0) == "pong"
    transport.close()
    assert created["closed"]
    assert transport.ws is None
    transport.close()  # idempotent


def test_websocket_transport_receive_returns_none_on_error(monkeypatch):
    class BrokenWS:
        def settimeout(self, timeout):
            pass

        def recv(self):
            raise TimeoutError("timed out")

        def send(self, msg):
            pass

        def close(self):
            pass

    fake_module = types.ModuleType("websocket")
    fake_module.create_connection = lambda *a, **k: BrokenWS()
    monkeypatch.setitem(sys.modules, "websocket", fake_module)
    transport = WebSocketTransport()
    transport.open()
    assert transport.receive(0.1) is None


def test_jsonrpc_timeout_raises(monkeypatch):
    class SilentTransport(FakeTransport):
        def send(self, message):
            pass  # never answers

    client = CortexClient(creds(), transport=SilentTransport())
    client.transport.open()
    with pytest.raises(CortexError, match="timed out"):
        client._call("getCortexInfo", {}, timeout=0.2)


def test_jsonrpc_error_response_raises():
    class ErrorTransport(FakeTransport):
        def send(self, message):
            request = json.loads(message)
            self.inbox.append(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": request["id"],
                        "error": {"code": -32600, "message": "invalid"},
                    }
                )
            )

    client = CortexClient(creds(), transport=ErrorTransport())
    client.transport.open()
    with pytest.raises(CortexError, match="invalid"):
        client._call("getCortexInfo", {})


def test_connect_transport_failure_marks_error():
    class ExplodingTransport(FakeTransport):
        def open(self):
            raise OSError("connection refused")

    client = CortexClient(creds(), transport=ExplodingTransport())
    with pytest.raises(CortexError, match="connection failed"):
        client.connect(timeout=0.5)
    assert client.state == CortexState.ERROR
    assert "refused" in client.error


def test_start_streaming_requires_ready_state():
    client = CortexClient(creds(), transport=FakeTransport())
    with pytest.raises(CortexError, match="connect"):
        client.start_streaming()


def test_listener_loop_consumes_stream_rows():
    transport = FakeTransport()
    client = CortexClient(creds(), transport=transport)
    client.connect(timeout=0.5)
    client.start_streaming()
    row = [1.0] * len(CHANNELS)
    transport.inject({"sid": "s1", "time": 0.0, "eeg": row})
    import time as time_module

    deadline = time_module.monotonic() + 2.0
    while client._eeg_queue.empty() and time_module.monotonic() < deadline:
        time_module.sleep(0.02)
    rows = client.read_eeg_rows()
    assert rows and rows[0] == row
    client.stop()


def test_listener_loop_survives_bad_json_and_death():
    transport = FakeTransport()
    client = CortexClient(creds(), transport=transport)
    client.connect(timeout=0.5)
    client.start_streaming()
    transport.inbox.insert(0, "not-json{{{")
    transport.fail_on_receive = True
    import time as time_module

    time_module.sleep(0.2)  # listener processes garbage then dies quietly
    transport.fail_on_receive = False
    client.stop()


def test_read_eeg_rows_respects_max_rows():
    client = CortexClient(creds(), transport=FakeTransport())
    row = [0.0] * len(CHANNELS)
    for _ in range(10):
        client._eeg_queue.put({"eeg": row})
    assert len(client.read_eeg_rows(max_rows=4)) == 4
    assert len(client.read_eeg_rows(max_rows=100)) == 6


def test_queue_full_drops_frames():
    client = CortexClient(creds(), transport=FakeTransport())
    for _ in range(600):
        client._handle_async({"sid": "s", "eeg": [0.0] * 14})
    assert client._eeg_queue.qsize() == 512  # overflow dropped, no crash


def test_parse_dev_edge_cases():
    client = CortexClient(creds(), transport=FakeTransport())
    client._parse_dev([])  # empty - no crash
    client._parse_dev([None, 1.0])
    assert client.headset.battery is None
    client._parse_dev([90, 1.0] + ["bad", None, 2.0] + [2.0] * 11)
    assert client.headset.battery == 90.0
    client._parse_dev("not-a-list")
    # partial quality below threshold
    client._parse_dev([50, 1.0] + [1.0] * 14)
    assert client.overall_quality == 0.0


def test_cortex_stream_requires_credentials(monkeypatch):
    monkeypatch.delenv("EMOTIV_CLIENT_ID", raising=False)
    monkeypatch.delenv("EMOTIV_CLIENT_SECRET", raising=False)
    with pytest.raises(CortexError, match="EMOTIV_CLIENT_ID"):
        CortexStream()


def test_cortex_stream_zero_fill_and_repeat_last():
    transport = FakeTransport()
    client = CortexClient(creds(), transport=transport)
    client.connect(timeout=0.5)
    stream = CortexStream(client=client)
    # Empty queue -> zeros.
    chunk = stream.read()
    assert np.allclose(chunk, 0.0)
    # One row -> repeated to fill the chunk.
    client._eeg_queue.put({"eeg": [7.0] * len(CHANNELS)})
    chunk = stream.read()
    assert chunk.shape == (stream.config.chunk_size, len(CHANNELS))
    assert np.allclose(chunk[-1], 7.0)
    # Partial rows -> last row padding for the remainder.
    for _ in range(4):
        client._eeg_queue.put({"eeg": [3.0] * len(CHANNELS)})
    chunk = stream.read()
    assert np.allclose(chunk[5:], 3.0)


def test_cortex_stream_close_and_status():
    transport = FakeTransport()
    client = CortexClient(creds(), transport=transport)
    client.connect(timeout=0.5)
    stream = CortexStream(client=client)
    assert stream.status == "ready"
    stream.close()
    assert client.state == CortexState.DISCONNECTED
    assert transport.closed


def test_stop_tolerates_close_failure():
    class BadCloseTransport(FakeTransport):
        def send(self, message):
            request = json.loads(message)
            if request["method"] == "updateSession":
                return  # never answers -> timeout inside stop
            super().send(message)

    client = CortexClient(creds(), transport=BadCloseTransport())
    client.connect(timeout=0.5)
    client.start_streaming()
    # Patch the call timeout small for speed.
    original = client._call

    def fast_call(method, params, timeout=0.2):
        return original(method, params, timeout)

    client._call = fast_call
    client.stop()
    assert client.state == CortexState.DISCONNECTED
