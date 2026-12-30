"""End-to-end Emotiv Studio workflow: stimuli → session → responses → comparison."""

from __future__ import annotations

import json
from pathlib import Path

from test_integration import make_controller

from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec


def media_spec() -> ExperimentSpec:
    return ExperimentSpec(
        name="studio media test",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 4.0),
            ExperimentPhase(
                "exposure",
                "Exposure",
                "",
                20.0,
                "low",
                False,
                "none",
                stimuli={
                    "name": "creative test",
                    "mode": "counterbalanced",
                    "loop": True,
                    "items": [
                        {
                            "key": "ad_a",
                            "kind": "text",
                            "content": "Variant A creative",
                            "duration": 3.0,
                            "label": "hero",
                            "variant": "A",
                        },
                        {
                            "key": "ad_b",
                            "kind": "text",
                            "content": "Variant B creative",
                            "duration": 3.0,
                            "label": "hero",
                            "variant": "B",
                        },
                    ],
                },
            ),
        ),
    )


def run_session(ctl, seconds: float) -> None:
    ctl.startExperiment()
    ticks = int(seconds / (ctl.config.chunk_size / ctl.config.sampling_rate))
    for _ in range(ticks):
        if not ctl._running:
            break
        ctl._tick()


def test_stimulus_events_lock_to_session_clock(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = media_spec()
    run_session(ctl, 30.0)
    events = [event for event in ctl._events if event.get("type") == "stimulus_started"]
    assert len(events) >= 3  # two variants in a loop over a 16 s exposure phase
    keys = [event["stimulus"] for event in events]
    assert "ad_a" in keys and "ad_b" in keys
    # Counterbalanced rotation: exactly one ordering per participant index.
    first_two = keys[:2]
    assert first_two in (["ad_a", "ad_b"], ["ad_b", "ad_a"])
    assert all(event["phase"] == "exposure" for event in events)
    assert all(event["variant"] in {"A", "B"} for event in events)
    # Timestamps are monotonically increasing within the exposure window.
    times = [event["time"] for event in events]
    assert times == sorted(times)


def test_presenter_qml_state_exposes_current_stimulus(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = media_spec()
    ctl.startExperiment()
    # Tick through baseline into the exposure phase until a stimulus is live.
    for _ in range(int(11.0 / (ctl.config.chunk_size / ctl.config.sampling_rate))):
        ctl._tick()
    assert ctl.stimulusActive
    assert ctl.stimulusKind == "text"
    assert ctl.stimulusContent in {"Variant A creative", "Variant B creative"}
    assert ctl.stimulusLabel == "hero"
    assert "presented" in ctl.stimulusSummary


def test_export_includes_responses_and_comparison(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = media_spec()
    run_session(ctl, 30.0)
    out = Path(ctl.exportSession())
    payload = json.loads(out.read_text())
    responses = payload["responses"]
    assert responses["per_stimulus"], "stimulus events should produce response rows"
    assert "A" in responses["per_variant"] and "B" in responses["per_variant"]
    for variant_summary in responses["per_variant"].values():
        assert "attention" in variant_summary["metrics"]
    assert payload["responses_file"].endswith("-responses.csv")
    assert (out.parent / payload["responses_file"]).exists()
    comparison = payload["comparison"]
    controls = [row for row in comparison if row["is_control"]]
    assert len(controls) == 1
    assert payload["compare_file"].endswith("-compare.png")
    assert (out.parent / payload["compare_file"]).exists()


def test_stimulus_spec_roundtrip_preserves_inline_items():
    spec = media_spec()
    payload = spec.to_dict()
    restored = ExperimentSpec.from_dict(payload)
    exposure = next(phase for phase in restored.phases if phase.key == "exposure")
    assert exposure.stimuli["items"][0]["key"] == "ad_a"


def test_invalid_stimuli_reported_not_raised(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    bad = ExperimentSpec(
        name="bad stimuli",
        phases=(
            ExperimentPhase(
                "exposure",
                "Exposure",
                "",
                8.0,
                "low",
                False,
                "none",
                stimuli={
                    "name": "bad",
                    "items": [{"key": "x", "kind": "hologram", "content": "z"}],
                },
            ),
        ),
    )
    ctl.spec = bad
    run_session(ctl, 8.0)
    assert ctl.presenter is None or ctl.presenter.summary()["items"] == 0
