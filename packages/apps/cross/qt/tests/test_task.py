"""Sustained-attention task tests."""

from emotive_eeg_desktop.core.task import SustainedAttentionTask


def test_task_sequence_is_deterministic_and_balanced():
    a = SustainedAttentionTask()
    b = SustainedAttentionTask()
    assert a.sequence == b.sequence
    assert 0.15 < a.target_count / len(a.sequence) < 0.30
    assert all(len(symbol) == 1 for symbol, _target in a.sequence)


def test_task_tracks_hit_and_false_alarm():
    task = SustainedAttentionTask()
    events = task.advance(0.125, True)
    assert events[0]["type"] == "stimulus_started"
    symbol, target = task.sequence[0]
    if target:
        assert task.respond()["outcome"] == "hit"
        assert task.hits == 1
    else:
        assert task.respond()["outcome"] == "false_alarm"
        assert task.false_alarms == 1
    assert symbol == task.symbol


def test_task_marks_unanswered_targets_as_missed():
    task = SustainedAttentionTask(count=8, seed=1)
    task.advance(0.125, True)
    while not task.sequence[task.index][1]:
        task.advance(1.0, True)
    events = task.advance(1.0, True)
    assert any(event["type"] == "stimulus_missed" for event in events)
    assert task.misses == 1
