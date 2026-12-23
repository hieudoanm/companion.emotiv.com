"""n-back and oddball task validation tests."""

from emotive_eeg_desktop.core.tasks import NBackTask, OddballTask, create_task


def run_task(task, seconds, respond_every=0):
    events = []
    steps = int(seconds / 0.1)
    for step in range(steps):
        events.extend(task.advance(0.1, True))
        if respond_every and step % respond_every == 0:
            events.append(task.respond())
    return events


def test_nback_targets_counted_and_hits():
    task = NBackTask(n=2)
    assert create_task("nback").n == 2
    events = run_task(task, 30)
    starts = [e for e in events if e.get("type") == "stimulus_started"]
    assert len(starts) >= 10
    assert any(e["target"] for e in starts)
    summary = task.summary()
    assert summary["task"] == "2-back"
    assert summary["targets_presented"] >= 1


def test_nback_hit_and_false_alarm():
    task = NBackTask(n=2)
    task.advance(0.1, True)  # first stimulus
    while not task._is_target(task.index) and task.index < 30:
        task.time += task.interval
        task.advance(0.0, True)
    result = task.respond()
    assert result["outcome"] == "hit"
    task.respond()
    assert task.hits == 1


def test_oddball_no_consecutive_deviants():
    task = OddballTask()
    for a, b in zip(task.sequence, task.sequence[1:], strict=False):
        assert not (a and b)


def test_oddball_deviant_response():
    task = OddballTask()
    run_task(task, 5)
    assert task.summary()["stimuli_presented"] >= 3
    # Find a deviant stimulus and respond to it.
    task.reset()
    task.advance(0.1, True)
    while not task.sequence[task.index] and task.index < len(task.sequence) - 2:
        task.time += task.interval
        task.advance(0.0, True)
    result = task.respond()
    assert result["outcome"] == "hit"


def test_oddball_symbol_and_instruction():
    task = OddballTask()
    assert "circle" in task.instruction
    task.advance(0.1, True)
    assert task.symbol in {"o", "O"}


def test_create_task_factory():
    assert create_task("cpt") is not None
    assert create_task("none") is None
