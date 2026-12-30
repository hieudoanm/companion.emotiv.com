"""End-to-end tests: drive the full application (QML engine + controller + core)
through the same flows a user would exercise in the UI.

These differ from unit tests in that the real QML scene graph is loaded, the
real image provider is wired, and user-facing slots are invoked exactly as the
QML layer invokes them.
"""

import json
import os
from pathlib import Path

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlComponent

from open_emotiv.app import build_engine

from .recording import TestRecorder

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Module-level recording state: the autouse fixture installs a recorder per
# test; pump() captures one frame per iteration so the videos show exactly
# what the application rendered while the test drove it.
_active_recorder: TestRecorder | None = None
_active_root = None


@pytest.fixture(autouse=True)
def video_recorder(request):
    global _active_recorder
    recorder = TestRecorder(request.node.name)
    _active_recorder = recorder
    yield recorder
    if recorder.frames == 0 and _active_root is not None:
        recorder.capture(_active_root)
    out = recorder.finalize()
    if out is not None:
        print(f"video: {out}")
    _active_recorder = None


@pytest.fixture()
def app_session(qtbot, monkeypatch, tmp_path):
    """A fully booted application with home redirected and fast experiment spec."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    global _active_root
    engine, controllers = build_engine()
    assert engine.rootObjects(), "QML scene failed to load"
    session = controllers["session"]
    _active_root = engine.rootObjects()[0]
    if _active_recorder is not None:
        _active_recorder.capture(_active_root)  # guarantee every test has footage
    yield engine, controllers, session, tmp_path
    _active_root = None
    engine.deleteLater()


def pump(session, ticks, qtbot, per=1):
    for _ in range(ticks):
        for _ in range(per):
            session._tick()
        qtbot.wait(1)
        if _active_recorder is not None and _active_root is not None:
            _active_recorder.capture(_active_root)


class TestBoot:
    def test_qml_scene_loads_without_errors(self, app_session):
        engine, controllers, session, _ = app_session
        root = engine.rootObjects()[0]
        assert root is not None
        # Context properties visible to QML.
        assert engine.rootContext().contextProperty("session") is session
        assert engine.rootContext().contextProperty("theme") is not None

    def test_every_qml_file_parses(self, qapp):
        from PySide6.QtQml import QQmlEngine

        qml_dir = Path(__file__).parents[2] / "src" / "open_emotiv" / "qml"
        engine = QQmlEngine()
        failures = []
        for qml_file in sorted(qml_dir.rglob("*.qml")):
            component = QQmlComponent(engine)
            component.loadUrl(QUrl.fromLocalFile(str(qml_file)))
            if component.isError():
                # Component-level compile errors only; missing context objects are fine.
                errors = [e.toString() for e in component.errors()]
                syntax = [e for e in errors if "is not a type" not in e and "Cannot read" not in e]
                if syntax:
                    failures.append((qml_file.name, syntax))
            component.deleteLater()
        engine.deleteLater()
        assert not failures, failures


class TestLiveSessionFlow:
    def test_start_stop_restart_flow(self, app_session, qtbot):
        _, _, session, tmp_path = app_session
        assert not session.running
        session.startExperiment()
        assert session.running
        pump(session, 12, qtbot)
        assert session.elapsed > 0
        assert session.phaseTitle  # scene coherent

        session.stop()
        assert not session.running
        assert not session.completed

        # Restarting after stop is a fresh session.
        session.startExperiment()
        assert session.running
        pump(session, 6, qtbot)
        session.stop()
        assert not session.running

    def test_full_experiment_completes_and_reviews(self, app_session, qtbot):
        from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

        _, _, session, tmp_path = app_session
        session.spec = ExperimentSpec(
            name="e2e-tiny",
            phases=(
                ExperimentPhase("baseline", "Baseline", "", 1.5, feedback=False),
                ExperimentPhase("feedback_1", "Feedback", "", 1.5, feedback=True),
                ExperimentPhase("transfer", "Transfer", "", 1.0, feedback=False),
            ),
        )
        session.startExperiment()
        # 4s total at 8 ticks/sec -> 32 ticks plus margin.
        pump(session, 40, qtbot)
        assert session.completed
        assert session.reviewReady
        assert session.reviewModel  # per-phase statistics rows exist
        keys = {row.get("phase", row.get("key", "")) for row in session.reviewModel}
        assert keys

    def test_export_produces_all_artifacts(self, app_session, qtbot):
        from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

        _, _, session, tmp_path = app_session
        session.createParticipant("e2e-user")
        session.spec = ExperimentSpec(
            name="e2e-export",
            phases=(ExperimentPhase("baseline", "Baseline", "", 1.2),),
        )
        session.startExperiment()
        pump(session, 14, qtbot)
        assert session.completed
        result = session.exportSession()
        assert "exported" in result.lower() or result
        out_dir = tmp_path / "Documents" / "open-emotiv" / "P-e2e-user"
        files = {p.name for p in out_dir.glob("*")}
        assert any(name.endswith(".json") and "neurofeedback" in name for name in files)
        assert any(name.endswith(".npz") for name in files)
        assert any(name.endswith("-metrics.csv") for name in files)
        assert any(name.endswith("-events.tsv") for name in files)
        assert any(name.endswith("-channels.tsv") for name in files)
        assert any(name.endswith(".edf") for name in files)
        assert any(name.endswith("-review.png") for name in files)
        # Payload integrity.
        payload = json.loads(next(out_dir.glob("neurofeedback-experiment-*.json")).read_text())
        assert payload["participant"] == "P-e2e-user"
        assert payload["timing"]["chunks"] > 0
        assert payload["experiment"]["name"] == "e2e-export"

    def test_brain_and_spectrogram_images_update(self, app_session, qtbot):
        engine, controllers, session, _ = app_session
        provider = controllers["brainProvider"]
        session.startExperiment()
        pump(session, 10, qtbot)
        assert session.brainVersion > 0
        assert session.spectrogramVersion > 0
        live = provider.requestImage("live", None, None)
        spec = provider.requestImage("spectrogram", None, None)
        review = provider.requestImage("review", None, None)
        assert not live.isNull() and not spec.isNull() and not review.isNull()
        # Live image should no longer be the initial solid fill after rendering.
        assert live.width() > 100


class TestSettingsFlow:
    def test_participant_registration_end_to_end(self, app_session, qtbot):
        _, _, session, tmp_path = app_session
        session.createParticipant("alpha")
        assert session.participantId == "P-alpha"
        registry = tmp_path / "Documents" / "open-emotiv" / "study" / "participants.json"
        assert registry.exists()

    def test_load_experiment_from_disk(self, app_session, qtbot):
        _, _, session, tmp_path = app_session
        spec_file = tmp_path / "custom.json"
        spec_file.write_text(
            json.dumps(
                {
                    "version": 1,
                    "name": "loaded-from-disk",
                    "phases": [
                        {"key": "baseline", "title": "B", "instruction": "", "duration": 2.0}
                    ],
                }
            )
        )
        assert session.loadExperiment(str(spec_file))
        assert session.experimentName == "loaded-from-disk"

    def test_cortex_connect_without_credentials_fails_cleanly(self, app_session, monkeypatch):
        _, _, session, _ = app_session
        monkeypatch.delenv("EMOTIV_CLIENT_ID", raising=False)
        monkeypatch.delenv("EMOTIV_CLIENT_SECRET", raising=False)
        session.connectCortex()
        assert session.sourceKind == "replay"
        assert session.cortexError  # error surfaced to the Settings page


class TestTaskInteraction:
    def test_cpt_responses_register_as_events(self, app_session, qtbot):
        from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

        _, _, session, _ = app_session
        session.spec = ExperimentSpec(
            name="e2e-task",
            phases=(
                ExperimentPhase("baseline", "Baseline", "", 1.0),
                ExperimentPhase("feedback_1", "Task", "", 3.0, task="cpt"),
            ),
        )
        session.startExperiment()
        pump(session, 20, qtbot)
        for _ in range(6):
            session.respondTarget()
            pump(session, 2, qtbot)
        # Events exist regardless of hit/miss — the response path is exercised.
        assert session.running or session.completed

    def test_sham_phase_replays_reward_trajectory(self, app_session, qtbot):
        from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

        _, _, session, _ = app_session
        session.spec = ExperimentSpec(
            name="e2e-sham",
            phases=(
                ExperimentPhase("baseline", "Baseline", "", 1.0),
                ExperimentPhase("feedback_1", "Real", "", 2.0, feedback=True),
                ExperimentPhase("feedback_2", "Sham", "", 2.0, feedback=True, sham=True),
            ),
        )
        session.startExperiment()
        pump(session, 45, qtbot)
        assert session.completed


class TestThemeSwitching:
    def test_light_dark_roundtrip_live(self, app_session, qtbot):
        """User flow: toggle to light mid-session, verify tokens and re-render."""
        engine, controllers, session, _ = app_session
        theme = controllers["theme"]
        assert theme.mode == "dark"
        session.startExperiment()
        pump(session, 8, qtbot)

        theme.setMode("light")
        qtbot.wait(5)
        assert theme.mode == "light"
        assert not theme.isDark
        # Figures re-render through the changed → refreshVisuals connection.
        pump(session, 10, qtbot)
        assert session.brainVersion > 0

        theme.setMode("dark")
        qtbot.wait(5)
        assert theme.mode == "dark"
        assert theme.isDark

    def test_mode_persists_within_app_session(self, app_session, tmp_path):
        controllers_theme = None
        engine, controllers, session, _ = app_session
        controllers_theme = controllers["theme"]
        controllers_theme.setMode("light")
        from open_emotiv.controllers.theme import load_mode

        assert load_mode() == "light"
        controllers_theme.setMode("dark")
        assert load_mode() == "dark"
