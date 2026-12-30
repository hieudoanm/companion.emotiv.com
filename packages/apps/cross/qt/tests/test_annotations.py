"""Post-session annotation store contracts."""

from __future__ import annotations

import pytest

from open_emotiv.core.annotations import Annotation, AnnotationStore


def test_add_sorts_by_time():
    store = AnnotationStore()
    store.add(10.0, "later")
    store.add(2.0, "earlier")
    assert [a.label for a in store.items()] == ["earlier", "later"]


def test_validation():
    store = AnnotationStore()
    with pytest.raises(ValueError):
        store.add(1.0, "")
    with pytest.raises(ValueError):
        store.add(-1.0, "bad time")
    with pytest.raises(ValueError):
        store.add(1.0, "bad kind", kind="nonsense")
    with pytest.raises(ValueError):
        Annotation(1.0, "x", duration=-1.0)


def test_remove_and_edit_by_sorted_index():
    store = AnnotationStore()
    store.add(5.0, "keep")
    store.add(1.0, "edit me")
    store.edit(0, label="edited", kind="artifact")
    assert store.items()[0].label == "edited"
    assert store.items()[0].kind == "artifact"
    removed = store.remove(1)
    assert removed.label == "keep"
    assert len(store) == 1
    with pytest.raises(IndexError):
        store.remove(9)


def test_roundtrip_persistence(tmp_path):
    path = tmp_path / "session-annotations.json"
    store = AnnotationStore(path)
    store.add(3.25, "blink artefact", kind="artifact", duration=0.5)
    store.save()
    loaded = AnnotationStore(path)
    assert len(loaded) == 1
    assert loaded.items()[0].time == 3.25
    assert loaded.items()[0].duration == 0.5


def test_to_events_joins_epoch_flow():
    store = AnnotationStore()
    store.add(2.0, "eyes closed", kind="marker")
    events = store.to_events()
    assert events[0]["type"] == "annotation"
    assert events[0]["value"] == "eyes closed"
    assert events[0]["time"] == 2.0


def test_segments_pairing():
    store = AnnotationStore()
    store.add(1.0, "rest", kind="segment_start")
    store.add(5.0, "rest end", kind="segment_end")
    store.add(6.0, "task", kind="segment_start")
    segments = store.segments()
    assert segments == [{"label": "rest", "start": 1.0, "end": 5.0}]
    # Unclosed final start pairs with the next start or stays open-ended.
    store.add(12.0, "task end", kind="segment_end")
    segments = store.segments()
    assert segments[1] == {"label": "task", "start": 6.0, "end": 12.0}


def test_in_range():
    store = AnnotationStore()
    store.add(1.0, "a")
    store.add(5.0, "b")
    store.add(9.0, "c")
    assert [a.label for a in store.in_range(2.0, 9.0)] == ["b", "c"]


def test_session_sidecar_convention(tmp_path):
    session = tmp_path / "neurofeedback-experiment-1.json"
    session.write_text("{}")
    store = AnnotationStore.for_session(session)
    assert store.path.name == "neurofeedback-experiment-1-annotations.json"
