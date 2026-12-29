"""Hardware-in-the-loop style tests using a scripted fake Cortex transport."""

import json

import numpy as np
import pytest

from emotive_eeg_desktop.core.cortex import (
    CortexClient,
    CortexCredentials,
    CortexError,
    CortexState,
    CortexStream,
)
from emotive_eeg_desktop.core.stream import CHANNELS


class FakeTransport:
    """Scripted transport: answers each JSON-RPC call and can emit stream rows."""

    def __init__(self, access_granted=True, headsets=None, subscribe_success=True):
        self.access_granted = access_granted
        self.headsets = (
            headsets if headsets is not None else [{"id": "EPOC-1234", "status": "connected"}]
        )
        self.subscribe_success = subscribe_success
        self.sent: list[dict] = []
        self.inbox: list[str] = []
        self.opened = False
        self.closed = False

    def open(self):
        self.opened = True

    def close(self):
        self.closed = True

    def send(self, message: str):
        request = json.loads(message)
        self.sent.append(request)
        result = self._result_for(request)
        self.inbox.append(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}))

    def inject_stream(self, message: dict):
        self.inbox.insert(0, json.dumps(message))

    def receive(self, timeout: float):
        if self.inbox:
            return self.inbox.pop(0)
        return None

    def _result_for(self, request):
        method = request["method"]
        if method == "getCortexInfo":
            return {"version": "2.0"}
        if method == "requestAccess":
            return {"accessGranted": self.access_granted}
        if method == "authorize":
            return {"cortexToken": "token-abc"}
        if method == "queryHeadsets":
            return {"headsets": self.headsets}
        if method == "controlDevice":
            return {"command": "connect"}
        if method == "createSession":
            return {"id": "session-1", "status": "active"}
        if method == "subscribe":
            if self.subscribe_success:
                return {"success": [{"streamName": "eeg"}, {"streamName": "dev"}], "failure": []}
            return {"success": [], "failure": [{"streamName": "eeg", "code": -32602}]}
        if method == "updateSession":
            return {"status": "closed"}
        raise AssertionError(f"unexpected method {method}")


def credentials():
    return CortexCredentials("id", "secret")


def test_full_connection_lifecycle():
    transport = FakeTransport()
    client = CortexClient(credentials(), transport=transport)
    client.connect(timeout=1.0)
    assert client.state == CortexState.READY
    assert client.headset.headset_id == "EPOC-1234"
    methods = [m["method"] for m in transport.sent]
    assert methods == [
        "getCortexInfo",
        "requestAccess",
        "authorize",
        "queryHeadsets",
        "controlDevice",
        "createSession",
    ]
    client.start_streaming()
    assert client.state == CortexState.STREAMING
    client.stop()
    assert client.state == CortexState.DISCONNECTED
    assert transport.closed


def test_access_denied_raises_and_waits():
    client = CortexClient(credentials(), transport=FakeTransport(access_granted=False))
    with pytest.raises(CortexError, match="approve the application"):
        client.connect(timeout=1.0)
    assert client.state == CortexState.WAITING_ACCESS


def test_no_headsets_found():
    client = CortexClient(credentials(), transport=FakeTransport(headsets=[]))
    with pytest.raises(CortexError, match="No Emotiv headset"):
        client.connect(timeout=0.5)
    assert client.state == CortexState.NO_HEADSET


def test_subscribe_failure_raises():
    client = CortexClient(credentials(), transport=FakeTransport(subscribe_success=False))
    client.connect(timeout=1.0)
    with pytest.raises(CortexError, match="subscription failed"):
        client.start_streaming()


def test_stream_reads_channel_rows_in_order():
    transport = FakeTransport()
    client = CortexClient(credentials(), transport=transport)
    client.connect(timeout=1.0)
    row = [float(i) for i in range(len(CHANNELS))] + [999.0, 888.0]  # metadata columns ignored
    transport.inject_stream({"sid": "session-1", "time": 0.0, "eeg": row})
    client._handle_async(json.loads(transport.receive(0)))
    rows = client.read_eeg_rows()
    assert len(rows) == 1
    assert rows[0] == [float(i) for i in range(len(CHANNELS))]


def test_cortex_stream_adapter_shape_and_zero_fill():
    transport = FakeTransport()
    client = CortexClient(credentials(), transport=transport)
    client.connect(timeout=1.0)
    stream = CortexStream(client=client)
    chunk = stream.read()
    assert chunk.shape == (stream.config.chunk_size, len(CHANNELS))
    assert np.allclose(chunk, 0.0)


def test_dev_stream_updates_contact_quality():
    client = CortexClient(credentials(), transport=FakeTransport())
    client._parse_dev([80, 1.0] + [2.0] * len(CHANNELS))
    assert client.headset.battery == 80.0
    assert client.overall_quality == 100.0
    assert len(client.contact_quality) == len(CHANNELS)
