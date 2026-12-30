"""Stimulus sequence, randomization, and presenter timing contracts."""

from __future__ import annotations

import pytest

from open_emotiv.core.stimuli import (
    Stimulus,
    StimulusPresenter,
    StimulusSequence,
    load_stimulus_source,
)


def sample_sequence(mode="fixed", gap=0.0, loop=False) -> StimulusSequence:
    return StimulusSequence(
        name="creative test",
        mode=mode,
        loop=loop,
        gap_seconds=gap,
        items=(
            Stimulus("a1", "image", "/tmp/a.png", 4.0, label="hero", variant="A"),
            Stimulus("b1", "image", "/tmp/b.png", 4.0, label="hero", variant="B"),
            Stimulus("t1", "text", "How did that make you feel?", 3.0, label="probe"),
        ),
    )


def test_validation():
    assert sample_sequence().validate() == []
    with pytest.raises(ValueError, match="no items"):
        StimulusSequence.from_dict({"name": "x", "items": []})
    with pytest.raises(ValueError, match="unknown stimulus kind"):
        StimulusSequence.from_dict(
            {
                "name": "x",
                "items": [{"key": "a", "kind": "hologram", "content": "c", "duration": 1}],
            }
        )
    with pytest.raises(ValueError, match="requires content"):
        StimulusSequence.from_dict(
            {"name": "x", "items": [{"key": "a", "kind": "text", "content": "", "duration": 1}]}
        )
    with pytest.raises(ValueError, match="unique"):
        StimulusSequence.from_dict(
            {
                "name": "x",
                "items": [
                    {"key": "a", "kind": "text", "content": "1", "duration": 1},
                    {"key": "a", "kind": "text", "content": "2", "duration": 1},
                ],
            }
        )


def test_roundtrip(tmp_path):
    sequence = sample_sequence(mode="random", gap=0.5, loop=True)
    path = sequence.save(tmp_path / "stimuli.json")
    loaded = StimulusSequence.load(path)
    assert loaded.name == "creative test"
    assert loaded.mode == "random"
    assert loaded.gap_seconds == 0.5
    assert loaded.loop is True
    assert len(loaded.items) == 3
    assert loaded.items[0].variant == "A"


def test_fixed_order():
    sequence = sample_sequence()
    keys = [item.key for item in sequence.order()]
    assert keys == ["a1", "b1", "t1"]


def test_random_order_is_reproducible_per_participant():
    sequence = sample_sequence(mode="random")
    first = [item.key for item in sequence.order(participant_index=3, seed=7)]
    again = [item.key for item in sequence.order(participant_index=3, seed=7)]
    other = [item.key for item in sequence.order(participant_index=4, seed=7)]
    assert first == again
    assert sorted(first) == ["a1", "b1", "t1"]
    assert first != other or sorted(other) == sorted(first)


def test_counterbalanced_rotation():
    sequence = sample_sequence(mode="counterbalanced")
    row0 = [item.key for item in sequence.order(participant_index=0)]
    row1 = [item.key for item in sequence.order(participant_index=1)]
    assert row0 == ["a1", "b1", "t1"]
    assert row1 == ["b1", "t1", "a1"]
    # Every position sees every item across the sample — order effects distribute.
    orders = [[i.key for i in sequence.order(participant_index=p)] for p in range(3)]
    columns = list(zip(*orders, strict=True))
    for column in columns:
        assert sorted(column) == ["a1", "b1", "t1"]


def test_total_duration_includes_gaps():
    assert sample_sequence(gap=1.0).total_duration() == pytest.approx(4 + 4 + 3 + 2 * 1.0)


def test_presenter_emits_time_locked_events():
    presenter = StimulusPresenter(sample_sequence())
    events = []
    for _ in range(int(14 / 0.125)):
        events.extend(presenter.advance(0.125, True))
    started = [e for e in events if e["type"] == "stimulus_started"]
    ended = [e for e in events if e["type"] == "stimulus_ended"]
    assert len(started) == 3
    assert len(ended) == 3
    assert started[0]["stimulus"] == "a1"
    assert started[0]["value"] == "hero"  # analysis grouping for ERP/response
    assert started[0]["variant"] == "A"
    assert started[1]["stimulus"] == "b1"
    assert presenter.exhausted


def test_presenter_timing_precision():
    presenter = StimulusPresenter(sample_sequence())
    events = []
    for _ in range(int(4.5 / 0.125)):
        events.extend(presenter.advance(0.125, True))
    ended = [e for e in events if e["type"] == "stimulus_ended"]
    assert len(ended) == 1
    assert ended[0]["task_time"] == pytest.approx(4.0, abs=0.13)


def test_presenter_gap_inserts_blank():
    presenter = StimulusPresenter(sample_sequence(gap=1.0))
    events = []
    for _ in range(int(4.5 / 0.125)):
        events.extend(presenter.advance(0.125, True))
    # After the first stimulus ends, the gap runs before stimulus two starts.
    started = [e for e in events if e["type"] == "stimulus_started"]
    assert len(started) == 1
    assert presenter.current is None  # blank during the gap


def test_presenter_loop_repeats():
    presenter = StimulusPresenter(sample_sequence(loop=True))
    events = []
    for _ in range(int(24 / 0.125)):
        events.extend(presenter.advance(0.125, True))
    started = [e for e in events if e["type"] == "stimulus_started"]
    assert len(started) > 3
    assert not presenter.exhausted


def test_presenter_inactive_is_frozen():
    presenter = StimulusPresenter(sample_sequence())
    assert presenter.advance(0.125, False) == []
    assert presenter.position == -1


def test_presenter_reset():
    presenter = StimulusPresenter(sample_sequence())
    for _ in range(20):
        presenter.advance(0.125, True)
    presenter.reset()
    assert presenter.position == -1
    assert presenter.presented == 0


def test_load_stimulus_source_variants(tmp_path):
    assert load_stimulus_source(None) is None
    assert load_stimulus_source("") is None
    inline = load_stimulus_source([{"key": "x", "kind": "text", "content": "hi", "duration": 2}])
    assert inline.items[0].key == "x"
    sequence = sample_sequence()
    path = sequence.save(tmp_path / "set.json")
    assert load_stimulus_source(str(path)).name == "creative test"
    assert load_stimulus_source(sequence) is sequence
    with pytest.raises(ValueError, match="unsupported"):
        load_stimulus_source(42)
