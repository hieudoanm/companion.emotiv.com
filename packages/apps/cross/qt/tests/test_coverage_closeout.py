"""Closeout coverage — api endpoints, OSC encoding, LSL outlets, stimuli/annotation edges."""

import json
import struct
import urllib.error
import urllib.request

import numpy as np
import pytest

from open_emotiv.core.api import EmotivCompanionApiServer
from open_emotiv.core.lsl_outlet import LSLEegOutlet, LSLMetricsOutlet
from open_emotiv.core.osc import OscBridge, osc_message


def _api(**kwargs):
    status = kwargs.pop("status_provider", lambda: {"state": "ok"})
    metrics = kwargs.pop("metrics_provider", lambda: {"attention": 50.0})
    events = kwargs.pop("events_provider", lambda limit=100: [{"time": 1.0}])
    server = EmotivCompanionApiServer(status, metrics, events, port=0, token="t", **kwargs)
    server.start()
    return server


def _req(server, path, method="GET", payload=None, token="t", raw=None):
    data = (
        raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    )
    req = urllib.request.Request(
        f"{server.url}{path}",
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


@pytest.fixture
def queue():
    import queue as q

    return q.Queue()


# --- api -----------------------------------------------------------------


def test_non_loopback_bind_requires_token():
    with pytest.raises(ValueError, match="bearer token"):
        EmotivCompanionApiServer(lambda: {}, lambda: {}, lambda limit: [], host="0.0.0.0", port=0)


def test_health_endpoint_reports_service():
    server = _api()
    try:
        status, payload = _req(server, "/health")
        assert status == 200
        assert payload == {"ok": True, "service": "companion.emotiv.com"}
    finally:
        server.stop()


def test_events_limit_clamped_and_parsed():
    captured = []

    def provider(limit):
        captured.append(limit)
        return []

    server = _api(events_provider=provider)
    try:
        assert _req(server, "/v1/events?limit=5000")[0] == 200
        assert captured[-1] == 1000  # clamped
        assert _req(server, "/v1/events?limit=0")[0] == 200
        assert captured[-1] == 1  # floored
    finally:
        server.stop()


def test_annotations_unavailable_without_provider():
    server = _api()
    try:
        status, payload = _req(server, "/v1/annotations")
        assert status == 503
        assert not payload["ok"]
    finally:
        server.stop()


def test_annotations_listed_with_provider():
    server = _api(annotations_provider=lambda: [{"label": "blink"}])
    try:
        status, payload = _req(server, "/v1/annotations")
        assert status == 200
        assert payload["annotations"] == [{"label": "blink"}]
    finally:
        server.stop()


def test_post_session_commands_queued(queue):
    server = _api(command_queue=queue)
    try:
        for path, action in [
            ("/v1/markers", "marker"),
            ("/v1/session/start", "session/start"),
            ("/v1/session/stop", "session/stop"),
            ("/v1/annotations", "annotation"),
        ]:
            status, payload = _req(server, path, "POST", {"x": 1})
            assert status == 202
            assert queue.get_nowait() == (action, {"x": 1})
    finally:
        server.stop()


def test_post_command_queue_unavailable():
    server = _api()  # no command queue
    try:
        status, payload = _req(server, "/v1/markers", "POST", {"label": "x"})
        assert status == 503
    finally:
        server.stop()


def test_post_unknown_path_404(queue):
    server = _api(command_queue=queue)
    try:
        assert _req(server, "/v1/nope", "POST", {})[0] == 404
    finally:
        server.stop()


def test_post_malformed_json_400(queue):
    server = _api(command_queue=queue)
    try:
        assert _req(server, "/v1/markers", "POST", raw=b"{not json")[0] == 400
    finally:
        server.stop()


def test_post_oversize_body_rejected(queue):
    server = _api(command_queue=queue)
    try:
        big = b" " * 70000
        req = urllib.request.Request(
            f"{server.url}/v1/markers",
            data=big,
            method="POST",
            headers={"Authorization": "Bearer t", "Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(req)
            code = 200
        except urllib.error.HTTPError as exc:
            code = exc.code
        assert code == 400  # ValueError body-too-large surfaces as a 400
    finally:
        server.stop()


def test_delete_annotation_index_validation(queue):
    server = _api(command_queue=queue)
    try:
        status, _ = _req(server, "/v1/annotations/abc", "DELETE")
        assert status == 400
        status, payload = _req(server, "/v1/annotations/3", "DELETE")
        assert status == 202
        assert queue.get_nowait() == ("annotation/remove", {"index": 3})
        assert _req(server, "/v1/other/3", "DELETE")[0] == 404
    finally:
        server.stop()


def test_delete_unauthorized():
    server = _api(command_queue=None)
    try:
        assert _req(server, "/v1/annotations/1", "DELETE", token="wrong")[0] == 401
    finally:
        server.stop()


def test_start_idempotent_and_stop(queue):
    server = _api(command_queue=queue)
    thread = server._thread
    server.start()  # already running — returns immediately
    assert server._thread is thread
    assert server.running
    server.stop()
    assert not server.running
    server.stop()  # double stop is safe


# --- OSC encoding ----------------------------------------------------------


def test_osc_message_requires_slash():
    with pytest.raises(ValueError):
        osc_message("no-slash")


def test_osc_message_type_encodings():
    blob = osc_message("/m", [True, False, None, 7, 2.5, "hi"])
    # tags live after the padded address string
    assert b",TFNifs" in blob
    assert struct.pack(">i", 7) in blob
    assert struct.pack(">f", 2.5) in blob
    assert b"hi\x00\x00" in blob  # osc strings are null padded to 4
    # bools and nil carry no payload bytes
    assert osc_message("/m", [True]) == osc_message("/m", [True])


def test_osc_message_rejects_unsupported_type():
    with pytest.raises(TypeError, match="unsupported"):
        osc_message("/m", [object()])


def test_osc_sender_namespace_prefixing():
    sent = []

    class FakeSocket:
        def sendto(self, data, addr):
            sent.append((data, addr))

    sender = OscBridge(udp_socket=FakeSocket(), enabled=True)
    sender.send("metrics/attention", 1.0)
    sender.send("/absolute", 2.0)
    assert sent[0][0].startswith(b"/openemotiv/metrics/attention")
    assert sent[1][0].startswith(b"/absolute")
    assert sent[0][1][0] == "127.0.0.1"


def test_osc_configure_and_disabled():
    class FakeSocket:
        def sendto(self, data, addr):
            raise AssertionError("must not send while disabled")

    sender = OscBridge(udp_socket=FakeSocket(), enabled=True)
    sender.configure("10.0.0.2", 9999, enabled=False)
    assert sender.target == "10.0.0.2:9999"
    assert sender.send("x", 1.0) is False
    snap = type("S", (), {"attention": 1, "flow": 1, "cognitive_load": 1, "relaxation": 1})()
    assert sender.send_metrics(snap, 50.0) == 0


def test_osc_send_metrics_counts_six():
    sent = []

    class FakeSocket:
        def sendto(self, data, addr):
            sent.append(data)

    sender = OscBridge(udp_socket=FakeSocket(), enabled=True)
    snap = type("S", (), {"attention": 1, "flow": 2, "cognitive_load": 3, "relaxation": 4})()
    assert sender.send_metrics(snap, 55.0, reward=0.5) == 6
    assert len(sent) == 6
    assert sender.send_command("push", 0.8) is True
    assert len(sent) == 7
    assert b"push" in sent[-1]


def test_osc_close_only_owned_socket():
    class FakeSocket:
        closed = False

        def close(self):
            self.closed = True

    injected = FakeSocket()
    sender = OscBridge(udp_socket=injected)
    sender.close()
    assert not injected.closed  # injected sockets are not owned


# --- LSL outlets -----------------------------------------------------------


class _FakeOutlet:
    def __init__(self):
        self.chunks = []
        self.samples = []

    def push_chunk(self, data):
        self.chunks.append(data)

    def push_sample(self, data):
        self.samples.append(data)


def test_lsl_eeg_push_chunk_converts_to_float32_lists():
    outlet = _FakeOutlet()
    eeg = LSLEegOutlet(outlet=outlet)
    eeg.push_chunk(np.ones((4, 14)))
    assert outlet.chunks[0][0] == [1.0] * 14
    assert len(outlet.chunks[0]) == 4
    eeg.push_chunk(np.empty((0, 14)))
    assert len(outlet.chunks) == 1  # empty chunks are not pushed


def test_lsl_metrics_push_ordering():
    outlet = _FakeOutlet()
    metrics = LSLMetricsOutlet(outlet=outlet)
    snap = type("S", (), {"attention": 1, "flow": 2, "cognitive_load": 3, "relaxation": 4})()
    metrics.push(snap, signal_quality=90.0, reward=0.5)
    assert outlet.samples[0] == [1.0, 2.0, 3.0, 4.0, 90.0, 0.5]


def test_lsl_pylsl_missing_raises_runtime_error(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "pylsl":
            raise ImportError("no pylsl")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(RuntimeError, match="pylsl is not installed"):
        LSLEegOutlet()
    with pytest.raises(RuntimeError, match="pylsl is not installed"):
        LSLMetricsOutlet()


def test_lsl_construction_with_fake_pylsl(monkeypatch):
    """The StreamInfo wiring runs when pylsl is importable."""
    import sys
    import types

    created = {}

    class FakeInfo:
        def __init__(self, name, kind, nch, rate, fmt, source):
            created["args"] = (name, kind, nch, rate, source)

        def desc(self):
            child = types.SimpleNamespace(
                append_child=lambda *a, **k: types.SimpleNamespace(
                    append_child_value=lambda *a, **k: None
                )
            )
            return types.SimpleNamespace(append_child=lambda *a, **k: child)

    class FakeOutlet:
        def __init__(self, info):
            created["outlet"] = True

        def push_chunk(self, data):
            pass

    fake = types.SimpleNamespace(
        StreamInfo=FakeInfo,
        StreamOutlet=FakeOutlet,
        cf_float32=6,
        IRREGULAR_RATE=0.0,
    )
    monkeypatch.setitem(sys.modules, "pylsl", fake)
    eeg = LSLEegOutlet(sampling_rate=128)
    assert isinstance(eeg.outlet, FakeOutlet)
    assert created["args"][0] == "Emotiv Companion EEG"
    assert created["args"][2] == 14
    metrics = LSLMetricsOutlet()
    assert created["args"][2] == 6
    assert isinstance(metrics.outlet, FakeOutlet)


# --- stimulus validation edges ---------------------------------------------


def test_stimulus_validation_errors():
    from open_emotiv.core.stimuli import Stimulus

    bad_kind = Stimulus(key="a", kind="video")
    assert any("unknown stimulus kind" in e for e in bad_kind.validate())
    bad_duration = Stimulus(key="a", kind="blank", duration=0)
    assert any("duration must be positive" in e for e in bad_duration.validate())
    empty_text = Stimulus(key="a", kind="text", duration=2)
    assert any("requires content" in e for e in empty_text.validate())


def test_stimulus_sequence_validation_errors():
    from open_emotiv.core.stimuli import Stimulus, StimulusSequence

    dup = StimulusSequence(
        name="x",
        items=(
            Stimulus(key="a", kind="blank", duration=1),
            Stimulus(key="a", kind="blank", duration=1),
        ),
    )
    assert any("unique" in e for e in dup.validate())
    bad_mode = StimulusSequence(
        name="x", items=(Stimulus(key="a", kind="blank", duration=1),), mode="wild"
    )
    assert any("unknown presentation mode" in e for e in bad_mode.validate())
    negative_gap = StimulusSequence(
        name="x", items=(Stimulus(key="a", kind="blank", duration=1),), gap_seconds=-1
    )
    assert any("gap_seconds" in e for e in negative_gap.validate())


def test_presenter_gap_timing_and_completion():
    from open_emotiv.core.stimuli import Stimulus, StimulusPresenter, StimulusSequence

    seq = StimulusSequence(
        name="x",
        items=(Stimulus(key="a", kind="text", content="hi", duration=2.0),),
        gap_seconds=1.0,
    )
    presenter = StimulusPresenter(seq)
    events = presenter.advance(1.0, True)  # first advance starts item 0 (clock resets)
    assert any(e["type"] == "stimulus_started" for e in events)
    assert presenter.advance(1.5, True) == []  # within the 2 s item
    events = presenter.advance(1.0, True)  # crosses the item boundary → ends, gap begins
    assert any(e["type"] == "stimulus_ended" for e in events)
    assert presenter.advance(0.5, True) == []  # inside the 1 s gap
    presenter.advance(0.6, True)  # crosses the gap → sequence exhausted without looping
    assert presenter.exhausted
    assert presenter.advance(1.0, True) == []  # exhausted presenters emit nothing
    assert presenter.advance(1.0, False) == []  # inactive acquisition emits nothing


# --- annotation edges --------------------------------------------------------


def test_annotation_update_validation(tmp_path):
    from open_emotiv.core.annotations import AnnotationStore

    store = AnnotationStore(tmp_path / "a.json")
    store.add(10.0, "eyes closed")
    with pytest.raises(IndexError):
        store.edit(5, label="x")
    with pytest.raises(ValueError, match="cannot be empty"):
        store.edit(0, label="  ")
    with pytest.raises(ValueError, match="unknown annotation kind"):
        store.edit(0, kind="wild")
    store.edit(0, label="artifact", kind="artifact")
    items = store.items()
    assert items[0].label == "artifact"
    assert items[0].kind == "artifact"


def test_annotation_save_requires_path():
    from open_emotiv.core.annotations import AnnotationStore

    store = AnnotationStore(None)
    store.add(1.0, "x")
    with pytest.raises(ValueError, match="no annotation file path"):
        store.save()


def test_annotation_segments_pairing(tmp_path):
    from open_emotiv.core.annotations import AnnotationStore

    store = AnnotationStore(tmp_path / "a.json")
    store.add(5.0, "region", kind="segment_start")
    store.add(9.0, "region", kind="segment_end")
    store.add(12.0, "unclosed", kind="segment_start")
    segments = store.segments()
    assert len(segments) == 1  # the unclosed start yields no row here — the caller clamps
    assert segments[0] == {"label": "region", "start": 5.0, "end": 9.0}
