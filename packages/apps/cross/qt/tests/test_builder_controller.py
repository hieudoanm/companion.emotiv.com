"""Controller-level visual-builder workflow contracts."""

from __future__ import annotations

import json

from test_integration import make_controller


def test_builder_opens_with_copy_of_active_spec(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    assert not ctl.builderDirty
    rows = ctl.builderRows
    assert len(rows) == len(ctl.spec.phases)
    assert rows[0]["first"]
    assert ctl.builderErrors == []


def test_add_move_remove_phase_roundtrip(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    before = len(ctl.builderRows)
    ctl.builderAddPhase()
    assert len(ctl.builderRows) == before + 1
    assert ctl.builderDirty
    new_key = ctl.builderRows[-1]["key"]
    ctl.builderMovePhase(new_key, -1)
    rows = ctl.builderRows
    assert rows[-2]["key"] == new_key
    ctl.builderRemovePhase(new_key)
    assert len(ctl.builderRows) == before


def test_update_phase_coercion(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    key = ctl.builderRows[0]["key"]
    ctl.builderUpdatePhase(key, "duration", "90")
    assert ctl.builderRows[0]["duration"] == 90.0
    ctl.builderUpdatePhase(key, "title", "Renamed baseline")
    assert ctl.builderRows[0]["title"] == "Renamed baseline"
    # Bad coercion rejected, working copy unchanged.
    ctl.builderUpdatePhase(key, "duration", "not-a-number")
    assert ctl.builderRows[0]["duration"] == 90.0
    assert "rejected" in ctl._status.lower()


def test_update_stimuli_json(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    key = ctl.builderRows[0]["key"]
    payload = json.dumps({"name": "s", "items": [{"key": "a", "kind": "text", "content": "hi"}]})
    ctl.builderUpdatePhase(key, "stimuli", payload)
    assert ctl.builderRows[0]["stimuli"] == 1
    ctl.builderUpdatePhase(key, "stimuli", "")
    assert ctl.builderRows[0]["stimuli"] == 0
    ctl.builderUpdatePhase(key, "stimuli", "{broken json")
    assert ctl.builderRows[0]["stimuli"] == 0  # unchanged after rejection


def test_apply_requires_valid_spec(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    # Break the spec: zero duration is invalid but the coercion rejects it —
    # instead corrupt via sham-without-feedback which passes coercion.
    feedback_key = next(r["key"] for r in ctl.builderRows if r["feedback"])
    ctl.builderUpdatePhase(feedback_key, "feedback", "false")
    ctl.builderUpdatePhase(feedback_key, "sham", "true")
    # sham without feedback is invalid — apply must refuse.
    assert ctl.builderErrors
    assert not ctl.builderApply()
    # Fix and apply.
    ctl.builderUpdatePhase(feedback_key, "sham", "false")
    ctl.builderUpdatePhase(feedback_key, "feedback", "true")
    assert ctl.builderApply()
    assert not ctl.builderDirty


def test_save_and_reload(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    ctl.builderUpdateSpec("name", "Built in GUI")
    out = tmp_path / "built-experiment.json"
    assert ctl.builderSave(str(out))
    payload = json.loads(out.read_text())
    assert payload["name"] == "Built in GUI"
    # Reload into the builder.
    ctl.builderUpdateSpec("name", "changed again")
    assert ctl.builderLoadFile(str(out))
    assert ctl.builderName == "Built in GUI"


def test_hints_surface_in_controller(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.builderOpen()
    hints = ctl.builderHints
    assert isinstance(hints, list)
