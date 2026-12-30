"""Annotation endpoints on the loopback API."""

from __future__ import annotations

import json
import queue
import urllib.request

from open_emotiv.core.api import EmotivCompanionApiServer


def make_server(annotations=None):
    commands = queue.Queue()
    server = EmotivCompanionApiServer(
        lambda: {"running": False},
        lambda: {},
        lambda limit: [],
        commands,
        annotations_provider=lambda: list(annotations or []),
        port=0,
    )
    server.start()
    return server, commands


def get(server, path):
    with urllib.request.urlopen(f"{server.url}{path}", timeout=3) as response:
        return json.loads(response.read())


def post(server, path, payload):
    request = urllib.request.Request(
        f"{server.url}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=3) as response:
        return json.loads(response.read())


def delete(server, path):
    request = urllib.request.Request(f"{server.url}{path}", method="DELETE")
    with urllib.request.urlopen(request, timeout=3) as response:
        return json.loads(response.read())


def test_get_annotations():
    server, _commands = make_server([{"index": 0, "label": "a", "time": 1.0}])
    body = get(server, "/v1/annotations")
    assert body["ok"]
    assert body["annotations"][0]["label"] == "a"
    server.stop()


def test_post_annotation_queues_command():
    server, commands = make_server()
    body = post(server, "/v1/annotations", {"label": "eyes closed", "time": 4.0, "kind": "marker"})
    assert body["ok"] and body["queued"] == "annotation"
    action, payload = commands.get_nowait()
    assert action == "annotation"
    assert payload["label"] == "eyes closed"
    server.stop()


def test_delete_annotation_queues_remove():
    server, commands = make_server()
    body = delete(server, "/v1/annotations/2")
    assert body["ok"] and body["queued"] == "annotation/remove"
    action, payload = commands.get_nowait()
    assert action == "annotation/remove"
    assert payload["index"] == 2
    server.stop()


def test_delete_rejects_non_integer_index():
    server, _commands = make_server()
    try:
        delete(server, "/v1/annotations/abc")
        raise AssertionError("expected HTTP error")
    except Exception as exc:
        assert "400" in str(exc)
    server.stop()


def test_delete_unknown_path_is_404():
    server, _commands = make_server()
    try:
        delete(server, "/v1/nope")
        raise AssertionError("expected HTTP error")
    except Exception as exc:
        assert "404" in str(exc)
    server.stop()
