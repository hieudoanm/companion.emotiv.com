"""Local-first participant registry and session store.

Data stays on the researcher's machine under ~/Documents/emotive-eeg/study.
Participant identifiers are pseudonymous labels, never personal data.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path


def default_study_dir() -> Path:
    """Study root — resolved lazily so tests and embedders can redirect home."""
    return Path.home() / "Documents" / "emotive-eeg" / "study"


@dataclass
class Participant:
    participant_id: str
    created: float
    notes: str = ""
    sessions: list[str] = field(default_factory=list)


@dataclass
class SelfReport:
    focus: int = 0  # 1-5 Likert-style scales, 0 = not collected
    fatigue: int = 0
    stress: int = 0
    flow: int = 0

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


class StudyRegistry:
    """JSON-file registry of participants and their sessions."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or default_study_dir()
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "participants.json"
        self._participants: dict[str, Participant] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            payload = json.loads(self.path.read_text())
        except json.JSONDecodeError:
            return
        for row in payload.get("participants", []):
            participant = Participant(**row)
            self._participants[participant.participant_id] = participant

    def _save(self) -> None:
        payload = {"participants": [asdict(p) for p in self._participants.values()]}
        self.path.write_text(json.dumps(payload, indent=2) + "\n")

    def create_participant(self, label: str = "", notes: str = "") -> Participant:
        suffix = label.strip() or uuid.uuid4().hex[:6]
        participant_id = f"P-{suffix}"
        counter = 2
        base = participant_id
        while participant_id in self._participants:
            participant_id = f"{base}-{counter}"
            counter += 1
        participant = Participant(participant_id, time.time(), notes)
        self._participants[participant_id] = participant
        self._save()
        return participant

    def list_participants(self) -> list[Participant]:
        return sorted(self._participants.values(), key=lambda p: p.created)

    def get(self, participant_id: str) -> Participant | None:
        return self._participants.get(participant_id)

    def record_session(self, participant_id: str, session_file: str) -> None:
        participant = self._participants.get(participant_id)
        if participant is None:
            label = participant_id.removeprefix("P-")
            created = self.create_participant(label)
            if created.participant_id != participant_id:
                # Preserve the exact identifier the researcher used.
                self._participants.pop(created.participant_id)
                created.participant_id = participant_id
                self._participants[participant_id] = created
            participant = created
        participant.sessions.append(session_file)
        self._save()

    def session_files(self, participant_id: str) -> list[str]:
        participant = self._participants.get(participant_id)
        return list(participant.sessions) if participant else []

    def save_self_report(self, session_stem: Path, when: str, report: SelfReport) -> Path:
        """Store a pre/post-session self-report alongside the session export."""
        path = session_stem.with_name(f"{session_stem.name}-{when}-selfreport.json")
        payload = {"when": when, "time": time.time(), **report.as_dict()}
        path.write_text(json.dumps(payload, indent=2) + "\n")
        return path
