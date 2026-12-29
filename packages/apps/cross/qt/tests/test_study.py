"""Participant registry tests."""

import json

from emotive_eeg_desktop.core.study import SelfReport, StudyRegistry


def test_create_and_list_participants(tmp_path):
    registry = StudyRegistry(tmp_path)
    p1 = registry.create_participant("alpha")
    p2 = registry.create_participant("alpha")
    assert p1.participant_id == "P-alpha"
    assert p2.participant_id == "P-alpha-2"
    assert len(registry.list_participants()) == 2


def test_persistence_across_instances(tmp_path):
    registry = StudyRegistry(tmp_path)
    registry.create_participant("beta", notes="first pilot")
    reloaded = StudyRegistry(tmp_path)
    participant = reloaded.get("P-beta")
    assert participant is not None
    assert participant.notes == "first pilot"


def test_record_session(tmp_path):
    registry = StudyRegistry(tmp_path)
    registry.create_participant("gamma")
    registry.record_session("P-gamma", "session-1.json")
    registry.record_session("P-gamma", "session-2.json")
    assert registry.session_files("P-gamma") == ["session-1.json", "session-2.json"]
    payload = json.loads((tmp_path / "participants.json").read_text())
    assert payload["participants"][0]["sessions"]


def test_self_report_saved(tmp_path):
    registry = StudyRegistry(tmp_path)
    path = registry.save_self_report(tmp_path / "session-1", "pre", SelfReport(focus=4, stress=2))
    payload = json.loads(path.read_text())
    assert payload["focus"] == 4
    assert payload["when"] == "pre"
