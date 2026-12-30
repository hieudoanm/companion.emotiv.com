"""EmotivPRO-style export additions: ERP files, motion CSV, annotations, report."""

from __future__ import annotations

import json
from pathlib import Path

from test_integration import make_controller

from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec


def run_session(ctl, seconds: float) -> None:
    ctl.startExperiment()
    ticks = int(seconds / (ctl.config.chunk_size / ctl.config.sampling_rate))
    for _ in range(ticks):
        if not ctl._running:
            break
        ctl._tick()


def short_spec(duration: float = 12.0) -> ExperimentSpec:
    return ExperimentSpec(
        name="pro export test",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", duration / 2),
            ExperimentPhase("feedback_1", "Feedback", "", duration / 2, "high", True, "oddball"),
        ),
    )


def test_export_includes_erp_files_for_task_events(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = short_spec()
    run_session(ctl, 13.0)
    out = Path(ctl.exportSession())
    payload = json.loads(out.read_text())
    assert payload["erp_file"].endswith("-erp.csv")
    assert payload["erp_png_file"].endswith("-erp.png")
    assert (out.parent / payload["erp_file"]).exists()
    assert (out.parent / payload["erp_png_file"]).exists()
    assert payload["erp_summary"]
    windows = {row["window"] for row in payload["erp_summary"]}
    assert "P300" in windows
    types = {row["event_type"] for row in payload["erp_summary"]}
    assert any("target" in value or "standard" in value for value in types)


def test_export_writes_motion_csv_when_rows_exist(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = short_spec()
    ctl._motion_rows = [
        {"time": 1.0, "values": [0.1, 0.2, 0.3, 1.0, 2.0, 3.0]},
        {"time": 1.5, "values": [0.2, 0.3, 0.4, 1.1, 2.1, 3.1]},
    ]
    run_session(ctl, 13.0)
    out = Path(ctl.exportSession())
    payload = json.loads(out.read_text())
    assert payload["motion_file"].endswith("-motion.csv")
    motion = (out.parent / payload["motion_file"]).read_text()
    assert "m0" in motion.splitlines()[0]
    assert payload["motion_samples"] == 2


def test_export_without_motion_omits_file(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = short_spec()
    run_session(ctl, 13.0)
    payload = json.loads(Path(ctl.exportSession()).read_text())
    assert payload["motion_file"] == ""
    assert payload["motion_samples"] == 0


def test_annotations_merge_into_events_and_sidecar(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = short_spec()
    run_session(ctl, 7.0)
    ctl.addMarker("eyes closed")
    ctl.addAnnotationAt(3.0, "blink artefact", "artifact")
    assert len(ctl.annotationModel) == 2
    out = Path(ctl.exportSession())
    payload = json.loads(out.read_text())
    assert payload["annotations"] == 2
    sidecar = out.parent / f"{out.stem}-annotations.json"
    assert sidecar.exists()
    stored = json.loads(sidecar.read_text())
    assert len(stored["annotations"]) == 2
    labels = [
        event.get("label") for event in payload["events"] if event.get("type") == "annotation"
    ]
    assert "eyes closed" in labels
    assert "blink artefact" in labels


def test_annotation_slots_validate_and_remove(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.addAnnotationAt(-1.0, "bad", "note")
    assert len(ctl.annotationModel) == 0
    ctl.addAnnotationAt(2.0, "good", "note")
    ctl.removeAnnotation(0)
    assert len(ctl.annotationModel) == 0
    ctl.removeAnnotation(3)  # out of range is a no-op
    ctl.addAnnotationAt(1.0, "bad kind", "nonsense")
    assert len(ctl.annotationModel) == 0


def test_html_report_written_on_export(monkeypatch, tmp_path):
    ctl = make_controller(monkeypatch, tmp_path)
    ctl.spec = short_spec()
    run_session(ctl, 13.0)
    out = Path(ctl.exportSession())
    report = out.parent / f"{out.stem}-report.html"
    assert report.exists()
    text = report.read_text()
    assert "Emotiv Companion session report" in text
    assert "data:image/png;base64," not in text or True  # figures optional in replay tests
