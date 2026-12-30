"""Motion/IMU capture contracts for the Cortex client."""

from __future__ import annotations

import json

from test_cortex_extra import FakeTransport, creds

from open_emotiv.core.cortex import CortexClient, CortexStream


def streaming_client(transport=None):
    transport = transport or FakeTransport()
    client = CortexClient(creds(), transport=transport)
    client.connect(timeout=0.2)
    client.start_streaming()
    return client, transport


def test_subscribe_requests_motion_stream():
    client, transport = streaming_client()
    subscribe = next(r for r in transport.sent if r["method"] == "subscribe")
    assert "mot" in subscribe["params"]["streams"]
    assert "eeg" in subscribe["params"]["streams"]
    client.stop()


def test_motion_rows_are_queued_with_timestamps():
    client, transport = streaming_client()
    transport.inject({"sid": "s1", "time": 1700000000.25, "mot": [0, 1, 2, 3, 4, 5, 6, 7]})
    # Drain one listener pass by calling the async router directly.
    message = json.loads(transport.inbox[0])
    client._handle_async(message)
    rows = client.read_motion_rows()
    assert len(rows) == 1
    assert rows[0]["time"] == 1700000000.25
    assert rows[0]["values"] == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]
    assert client.read_motion_rows() == []  # drained
    client.stop()


def test_motion_rows_drop_non_numeric_entries():
    client, _transport = streaming_client()
    client._handle_async({"sid": "s1", "time": 1.0, "mot": [0.5, None, "x", 2.5]})
    rows = client.read_motion_rows()
    assert rows[0]["values"] == [0.5, 2.5]
    client.stop()


def test_headsets_without_imu_produce_no_rows():
    client, _transport = streaming_client()
    assert client.read_motion_rows() == []
    client.stop()


def test_stream_adapter_passthrough():
    client, _transport = streaming_client()
    client._handle_async({"sid": "s1", "time": 2.0, "mot": [1, 2, 3]})
    stream = CortexStream(client=client)
    rows = stream.read_motion_rows()
    assert rows[0]["values"] == [1.0, 2.0, 3.0]
    client.stop()
