"""Final coverage gaps: async routing, id preservation, task/review edges."""

import json

from emotive_eeg_desktop.core.cortex import CortexClient, CortexCredentials
from emotive_eeg_desktop.core.review import compute_review
from emotive_eeg_desktop.core.study import StudyRegistry
from emotive_eeg_desktop.core.tasks import NBackTask, OddballTask


class FakeTransport:
    def __init__(self):
        self.inbox = []

    def open(self):
        pass

    def close(self):
        pass

    def send(self, message):
        request = json.loads(message)
        # Inject an async EEG frame BEFORE the synchronous response to prove
        # interleaved stream data is routed to the queue, not dropped.
        self.inbox.append(json.dumps({"sid": "s1", "eeg": [1.0] * 14}))
        self.inbox.append(json.dumps({"sid": "s1", "dev": [80, 1.0] + [2.0] * 14}))
        self.inbox.append(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": {}}))

    def receive(self, timeout):
        return self.inbox.pop(0) if self.inbox else None


def test_async_frames_routed_during_synchronous_calls():
    client = CortexClient(CortexCredentials("a", "b"), transport=FakeTransport())
    client.transport.open()
    client._call("getCortexInfo", {}, timeout=0.5)
    rows = client.read_eeg_rows()
    assert len(rows) == 1  # the interleaved EEG frame landed in the queue
    assert client.overall_quality == 100.0  # dev frame parsed too


def test_record_session_preserves_exact_nonstandard_id(tmp_path):
    registry = StudyRegistry(tmp_path)
    registry.record_session("custom-id-no-prefix", "session.json")
    assert registry.get("custom-id-no-prefix") is not None
    assert registry.session_files("custom-id-no-prefix") == ["session.json"]


def test_nback_end_of_sequence_and_duplicate():
    task = NBackTask(count=10)
    for _ in range(300):
        task.advance(0.5, True)
    assert task.index == len(task.sequence) - 1
    # Duplicate response on a hit target.
    task.reset()
    task.advance(0.1, True)
    while not task._is_target(task.index):
        task.time += task.interval
        task.advance(0.0, True)
    task.respond()
    assert task.respond()["outcome"] == "duplicate"


def test_nback_symbol_empty_before_start():
    task = NBackTask()
    assert task.symbol == ""


def test_oddball_end_of_sequence():
    task = OddballTask(count=8)
    for _ in range(200):
        task.advance(0.5, True)
    assert task.index == len(task.sequence) - 1


def test_oddball_duplicate_hit():
    task = OddballTask()
    task.advance(0.1, True)
    while not task.sequence[task.index]:
        task.time += task.interval
        task.advance(0.0, True)
    task.respond()
    assert task.respond()["outcome"] == "duplicate"


def test_review_skips_events_without_phase():
    rows = [
        {
            "time": 0.0,
            "phase": "baseline",
            "attention": 50.0,
            "flow": 60.0,
            "cognitive_load": 40.0,
            "relaxation": 50.0,
            "signal_quality": 90.0,
        }
    ]
    events = [
        {"type": "response", "outcome": "hit", "reaction_ms": 500, "time": 0.5},  # no phase key
        {
            "type": "response",
            "outcome": "false_alarm",
            "reaction_ms": 400,
            "time": 0.6,
            "phase": "feedback_1",
        },
    ]
    review = compute_review(rows, events, {})
    assert "" not in review["task_performance"]
    assert review["task_performance"]["feedback_1"]["false_alarms"] == 1
