"""QML-facing neurofeedback experiment controller.

Integrates the full research pipeline: configurable experiment protocols,
real or replayed EEG acquisition, artifact-aware preprocessing, closed-loop
feedback control, cognitive tasks, participant management, statistics, and
interoperable exports.
"""

from __future__ import annotations

import json
import queue
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from open_emotiv.core.annotations import AnnotationStore
from open_emotiv.core.artifacts import ArtifactReport, detect_artifacts
from open_emotiv.core.cloud import LocalCloudStore
from open_emotiv.core.compare import compare_variants, render_comparison_png
from open_emotiv.core.cortex import CortexError, CortexStream
from open_emotiv.core.epochs import compute_erps, extract_epochs, render_erp_png, summarize_erps
from open_emotiv.core.experiment import ExperimentSpec, default_spec
from open_emotiv.core.export import (
    write_channels_tsv,
    write_dataset_description,
    write_edf,
    write_events_tsv,
    write_metrics_csv,
)
from open_emotiv.core.feedback import (
    FeedbackConfig,
    FeedbackController,
    FeedbackTarget,
    metric_for_target,
)
from open_emotiv.core.insights import generate_session_insights
from open_emotiv.core.longitudinal import (
    analyze_participant,
    cohort_summary,
    render_longitudinal_png,
)
from open_emotiv.core.lsl_outlet import LSLEegOutlet, LSLMetricsOutlet
from open_emotiv.core.metrics import MetricsSnapshot, compute_metrics
from open_emotiv.core.mobile import MOBILE_PAGE
from open_emotiv.core.osc import OscBridge
from open_emotiv.core.preprocessing import RealtimeBandpass, robust_clip
from open_emotiv.core.replay import ConditionReplay
from open_emotiv.core.response import response_summary_rows, stimulus_responses
from open_emotiv.core.review import compute_review, render_review_png
from open_emotiv.core.spectral import (
    compute_coherence,
    compute_psds,
    render_coherence_png,
    render_psd_png,
)
from open_emotiv.core.spectrogram import render_spectrogram_png
from open_emotiv.core.stats import session_statistics
from open_emotiv.core.stimuli import StimulusPresenter, load_stimulus_source
from open_emotiv.core.stream import CHANNELS, RingBuffer, StreamConfig
from open_emotiv.core.study import StudyRegistry
from open_emotiv.core.tasks import create_task
from open_emotiv.core.viz import render_brain_png

MAX_HISTORY = 180


class SessionController(QObject):
    metricsChanged = Signal()
    stateChanged = Signal()
    brainUpdated = Signal()
    reviewUpdated = Signal()
    studyChanged = Signal()
    builderChanged = Signal()

    def __init__(self, brain_provider, parent: QObject | None = None, theme=None) -> None:
        super().__init__(parent)
        self.config = StreamConfig()
        self.spec = default_spec()
        # Working copy for the visual builder; None until the builder opens.
        self._builder_spec: ExperimentSpec | None = None
        self._builder_dirty = False
        self.source_kind = "replay"
        self.source = ConditionReplay(self.config)
        self.cortex_stream: CortexStream | None = None
        self.cortex_status = "disconnected"
        self.cortex_error = ""
        self.filter = RealtimeBandpass(len(CHANNELS), self.config.sampling_rate)
        self.buffer = RingBuffer(self.config.sampling_rate * 32, len(CHANNELS))
        self.provider = brain_provider
        self._theme = theme
        self.registry = StudyRegistry()
        self.participant_id = ""
        target = FeedbackTarget(self.spec.feedback_target)
        self.feedback = FeedbackController(FeedbackConfig(target=target))
        self._artifact_report = ArtifactReport()
        self._api_command_queue: queue.Queue[tuple[str, dict]] = queue.Queue()
        self._mobile_token: str | None = None
        from open_emotiv.core.hub import load_hub_config

        saved_hub = load_hub_config()
        self._hub_url = str(saved_hub.get("url", ""))
        self._hub_token = str(saved_hub.get("token", ""))
        self._hub_live = bool(saved_hub.get("live", False))
        self._hub_relay = None
        self._mobile_url = ""
        self.api_server = None
        self.osc = OscBridge.from_environment()
        self._lsl_eeg_outlet: LSLEegOutlet | None = None
        self._lsl_metrics_outlet: LSLMetricsOutlet | None = None
        self._lsl_status = "disabled"
        self._last_export_files: list[Path] = []
        self._last_export_session_id = ""
        self._init_state()
        self.timer = QTimer(self)
        self.timer.setInterval(round(self.config.chunk_size / self.config.sampling_rate * 1000))
        self.timer.timeout.connect(self._tick)
        self.api_timer = QTimer(self)
        self.api_timer.setInterval(100)
        self.api_timer.timeout.connect(self._drain_api_commands)
        self.api_timer.start()
        self.hub_relay_timer = QTimer(self)
        self.hub_relay_timer.setInterval(2000)
        self.hub_relay_timer.timeout.connect(self._update_hub_relay)
        # The feed timer runs only while the relay is enabled — an idle
        # always-on Qt timer widens object-lifetime race windows for nothing.
        if self._hub_live and self.hubConfigured:
            QTimer.singleShot(0, self.enableHubLiveRelay)

    def _init_state(self) -> None:
        self._running = False
        self._completed = False
        self._status = "Ready — configure the experiment, then start"
        self._snapshot = self._empty_snapshot()
        self._series = [[0.0] * 160 for _ in CHANNELS]
        self._attention_history: list[float] = []
        self._flow_history: list[float] = []
        self._brain_version = 0
        self._viz_band = ""  # empty = composite engagement ratio; else a BANDS key
        self._viz_azim = -62.0
        self._viz_elev = 18.0
        self._spectrogram_version = 0
        self._tick_count = 0
        self._stream_time = 0.0
        self._phase_index = -1
        self._baseline_values: dict[str, list[float]] = {"attention": [], "flow": []}
        self._baseline: dict[str, float] = {}
        self._events: list[dict[str, object]] = []
        self._metric_rows: list[dict[str, object]] = []
        self._raw_chunks: list[np.ndarray] = []
        self._motion_rows: list[dict] = []
        self.annotations = AnnotationStore()
        self._quality = 100.0
        self._task_active = False
        self.task = create_task("cpt")
        self.presenter: StimulusPresenter | None = None
        self._sham_memory: list[float] = []
        self._review: dict = {}
        self._insights: dict = {}
        self._erp_rows: list[dict] = []
        self._spectral_rows: list[dict] = []
        self._longitudinal_rows: list[dict] = []
        self._longitudinal_sessions = 0
        self._cohort_rows: list[dict] = []
        self._response_rows: list[dict] = []
        self._comparison_rows: list[dict] = []
        self._review_png = b""
        self._reward = 0.0
        self._feedback_gated = False
        self._tick_wall_times: list[float] = []
        self._session_wall_start: float | None = None

    @staticmethod
    def _empty_snapshot() -> MetricsSnapshot:
        return MetricsSnapshot(0, 0, 0, 0, {}, {name: 0.0 for name in CHANNELS})

    # -- basic state -----------------------------------------------------------

    @Property(bool, notify=stateChanged)
    def running(self) -> bool:
        return self._running

    @Property(bool, notify=stateChanged)
    def completed(self) -> bool:
        return self._completed

    @Property(str, notify=stateChanged)
    def status(self) -> str:
        return self._status

    @Property(float, notify=metricsChanged)
    def attention(self) -> float:
        return self._snapshot.attention

    @Property(float, notify=metricsChanged)
    def flow(self) -> float:
        return self._snapshot.flow

    @Property(float, notify=metricsChanged)
    def cognitiveLoad(self) -> float:
        return self._snapshot.cognitive_load

    @Property(float, notify=metricsChanged)
    def relaxation(self) -> float:
        return self._snapshot.relaxation

    @Property(float, notify=metricsChanged)
    def engagementIndex(self) -> float:
        return float(self._snapshot.indices.get("engagement", 0.0))

    @Property(float, notify=metricsChanged)
    def workloadIndex(self) -> float:
        return float(self._snapshot.indices.get("workload", 0.0))

    @Property(float, notify=metricsChanged)
    def fatigueIndex(self) -> float:
        return float(self._snapshot.indices.get("fatigue", 0.0))

    @Property(float, notify=metricsChanged)
    def faaIndex(self) -> float:
        return float(self._snapshot.indices.get("faa", 50.0))

    @Property(list, notify=metricsChanged)
    def indexModel(self) -> list:
        labels = {
            "engagement": ("Engagement", "β/(α+θ) frontal · Pope 1995"),
            "workload": ("Workload", "frontal θ/parietal α · Gevins 2003"),
            "fatigue": ("Fatigue", "(α+θ)/β · Jap 2009"),
            "faa": ("Approach (FAA)", "ln(F4α)−ln(F3α) · Davidson 1998"),
            "arousal": ("Arousal", "β/α · Barry 2007"),
        }
        return [
            {
                "key": name,
                "label": label,
                "value": float(self._snapshot.indices.get(name, 0.0)),
                "method": method,
            }
            for name, (label, method) in labels.items()
        ]

    @Property(float, notify=metricsChanged)
    def signalQuality(self) -> float:
        return self._quality

    @Property(str, notify=metricsChanged)
    def artifactFlags(self) -> str:
        return ", ".join(self._artifact_report.flags) if self._artifact_report.flags else "clean"

    @Property(bool, notify=metricsChanged)
    def artifactActive(self) -> bool:
        return self._artifact_report.artifact

    @Property(float, notify=metricsChanged)
    def attentionDelta(self) -> float:
        return round(self._snapshot.attention - self._baseline.get("attention", 0.0), 1)

    @Property(bool, notify=stateChanged)
    def baselineReady(self) -> bool:
        return bool(self._baseline)

    @Property(float, notify=metricsChanged)
    def elapsed(self) -> float:
        return self._stream_time

    # -- experiment protocol ------------------------------------------------------

    def _phase(self):
        return self.spec.phase_at(self._stream_time)

    @Property(str, notify=stateChanged)
    def phaseTitle(self) -> str:
        return self._phase()[1].title

    @Property(str, notify=stateChanged)
    def phaseInstruction(self) -> str:
        return self._phase()[1].instruction

    @Property(float, notify=metricsChanged)
    def phaseProgress(self) -> float:
        return self._phase()[3]

    @Property(float, notify=metricsChanged)
    def phaseRemaining(self) -> float:
        _i, phase, phase_elapsed, _p = self._phase()
        return max(0.0, phase.duration - phase_elapsed)

    @Property(list, notify=stateChanged)
    def phaseModel(self) -> list[dict[str, object]]:
        return self.spec.phase_model(self._stream_time)

    @Property(bool, notify=stateChanged)
    def feedbackMasked(self) -> bool:
        _i, phase, _pe, _p = self._phase()
        return not phase.feedback and phase.key != "baseline" and self._running

    @Property(bool, notify=stateChanged)
    def shamActive(self) -> bool:
        return self._phase()[1].sham and self._running

    @Property(str, notify=stateChanged)
    def experimentName(self) -> str:
        return self.spec.name

    # -- feedback loop -----------------------------------------------------------

    @Property(float, notify=metricsChanged)
    def reward(self) -> float:
        return round(self._reward, 3)

    @Property(float, notify=metricsChanged)
    def feedbackThreshold(self) -> float:
        return round(self.feedback.state.threshold, 3)

    @Property(bool, notify=metricsChanged)
    def feedbackGated(self) -> bool:
        return self._feedback_gated

    @Property(bool, notify=stateChanged)
    def feedbackVisible(self) -> bool:
        _i, phase, _pe, _p = self._phase()
        return phase.feedback and self._running

    # -- task -----------------------------------------------------------------

    @Property(bool, notify=stateChanged)
    def taskActive(self) -> bool:
        return self._task_active and self._running

    @Property(str, notify=stateChanged)
    def taskSymbol(self) -> str:
        return self.task.symbol if self._task_active and self.task else ""

    @Property(str, notify=stateChanged)
    def taskSummary(self) -> str:
        if not self.task:
            return ""
        summary = self.task.summary()
        return (
            f"{summary['hits']}/{summary['targets_presented']} targets · "
            f"{summary['false_alarms']} false alarms"
        )

    # -- stimulus presentation -----------------------------------------------------

    @Property(bool, notify=stateChanged)
    def stimulusActive(self) -> bool:
        return self.presenter is not None and self.presenter.current is not None and self._running

    @Property(str, notify=stateChanged)
    def stimulusKind(self) -> str:
        current = self.presenter.current if self.presenter else None
        return current.kind if current else ""

    @Property(str, notify=stateChanged)
    def stimulusContent(self) -> str:
        current = self.presenter.current if self.presenter else None
        return current.content if current else ""

    @Property(str, notify=stateChanged)
    def stimulusLabel(self) -> str:
        current = self.presenter.current if self.presenter else None
        return current.analysis_label if current else ""

    @Property(str, notify=stateChanged)
    def stimulusSummary(self) -> str:
        if self.presenter is None:
            return ""
        summary = self.presenter.summary()
        return f"{summary['presented']}/{summary['items']} presented"

    # -- acquisition source -----------------------------------------------------

    @Property(str, notify=stateChanged)
    def sourceKind(self) -> str:
        return self.source_kind

    @Property(str, notify=stateChanged)
    def cortexStatus(self) -> str:
        return self.cortex_status

    @Property(str, notify=stateChanged)
    def cortexError(self) -> str:
        return self.cortex_error

    @Property(bool, notify=stateChanged)
    def oscEnabled(self) -> bool:
        return self.osc.enabled

    @Property(str, notify=stateChanged)
    def oscTarget(self) -> str:
        return self.osc.target

    @Property(bool, notify=stateChanged)
    def apiEnabled(self) -> bool:
        return self.api_server is not None and self.api_server.running

    @Property(int, notify=stateChanged)
    def apiPort(self) -> int:
        return self.api_server.port if self.api_server is not None else 0

    @Property(str, notify=stateChanged)
    def lslOutletStatus(self) -> str:
        return self._lsl_status

    @Property(list, notify=metricsChanged)
    def bandPower(self) -> list[dict[str, object]]:
        order = ["delta", "theta", "alpha", "beta", "gamma"]
        return [
            {"name": name, "value": round(self._snapshot.band_power.get(name, 0.0) * 100, 1)}
            for name in order
        ]

    @Property(list, notify=metricsChanged)
    def channelSeries(self) -> list[list[float]]:
        return self._series

    @Property(list, notify=metricsChanged)
    def attentionHistory(self) -> list[float]:
        return list(self._attention_history)

    @Property(list, notify=metricsChanged)
    def flowHistory(self) -> list[float]:
        return list(self._flow_history)

    @Property(int, notify=brainUpdated)
    def spectrogramVersion(self) -> int:
        return self._spectrogram_version

    @Property(int, notify=brainUpdated)
    def brainVersion(self) -> int:
        return self._brain_version

    # -- study / participant ------------------------------------------------------

    @Property(str, notify=studyChanged)
    def participantId(self) -> str:
        return self.participant_id

    @Property(list, notify=studyChanged)
    def participantModel(self) -> list[dict[str, object]]:
        return [
            {"id": p.participant_id, "sessions": len(p.sessions), "notes": p.notes}
            for p in self.registry.list_participants()
        ]

    @Slot(str)
    def createParticipant(self, label: str) -> None:
        participant = self.registry.create_participant(label)
        self.participant_id = participant.participant_id
        self._status = f"Participant {participant.participant_id} created"
        self.studyChanged.emit()
        self.stateChanged.emit()

    @Slot(str)
    def setParticipant(self, participant_id: str) -> None:
        if self.registry.get(participant_id):
            self.participant_id = participant_id
            self._status = f"Participant {participant_id} selected"
        else:
            self._status = f"Unknown participant {participant_id}"
        self.studyChanged.emit()
        self.stateChanged.emit()

    # -- annotations ---------------------------------------------------------------

    @Property(list, notify=stateChanged)
    def annotationModel(self) -> list[dict[str, object]]:
        return [
            {
                "index": index,
                "time": annotation.time,
                "label": annotation.label,
                "kind": annotation.kind,
                "duration": annotation.duration,
            }
            for index, annotation in enumerate(self.annotations.items())
        ]

    @Slot(str)
    def addMarker(self, label: str) -> None:
        """Drop a time-locked annotation at the current point in the session."""
        self.addAnnotationAt(self._stream_time, label, "marker")

    @Slot(float, str, str)
    def addAnnotationAt(self, when: float, label: str, kind: str = "note") -> None:
        try:
            self.annotations.add(when, label, kind)
        except ValueError as exc:
            self._status = f"Annotation rejected: {exc}"
            self.stateChanged.emit()
            return
        self._status = f"Annotation '{label.strip()}' at {when:.1f} s"
        self.stateChanged.emit()

    @Slot(int)
    def removeAnnotation(self, index: int) -> None:
        try:
            removed = self.annotations.remove(index)
        except IndexError:
            return
        self._status = f"Removed annotation '{removed.label}'"
        self.stateChanged.emit()

    # -- experiment builder ---------------------------------------------------------

    def _builder_working(self) -> ExperimentSpec:
        if self._builder_spec is None:
            self._builder_spec = self.spec
        return self._builder_spec

    def _builder_mutate(self, spec: ExperimentSpec) -> None:
        self._builder_spec = spec
        self._builder_dirty = spec != self.spec
        self.builderChanged.emit()

    @Slot()
    def builderOpen(self) -> None:
        """Start editing a fresh working copy of the active experiment."""
        self._builder_spec = self.spec
        self._builder_dirty = False
        self.builderChanged.emit()

    @Property(list, notify=builderChanged)
    def builderRows(self) -> list:
        from open_emotiv.core.builder import phase_rows

        return phase_rows(self._builder_working())

    @Property(list, notify=builderChanged)
    def builderErrors(self) -> list:
        return self._builder_working().validate()

    @Property(list, notify=builderChanged)
    def builderHints(self) -> list:
        from open_emotiv.core.builder import builder_hints

        return builder_hints(self._builder_working())

    @Property(bool, notify=builderChanged)
    def builderDirty(self) -> bool:
        return self._builder_dirty

    @Property(str, notify=builderChanged)
    def builderName(self) -> str:
        return self._builder_working().name

    @Property(float, notify=builderChanged)
    def builderTotalDuration(self) -> float:
        return self._builder_working().total_duration

    @Slot()
    def builderAddPhase(self) -> None:
        from open_emotiv.core.builder import add_phase

        self._builder_mutate(add_phase(self._builder_working()))

    @Slot(str)
    def builderRemovePhase(self, key: str) -> None:
        from open_emotiv.core.builder import remove_phase

        self._builder_mutate(remove_phase(self._builder_working(), key))

    @Slot(str, int)
    def builderMovePhase(self, key: str, direction: int) -> None:
        from open_emotiv.core.builder import move_phase

        self._builder_mutate(move_phase(self._builder_working(), key, direction))

    @Slot(str, str, str)
    def builderUpdatePhase(self, key: str, field_name: str, value: str) -> None:
        """Update one phase field from the GUI with type coercion.

        QML speaks strings; the spec is typed. Coercion failures surface as
        status messages instead of corrupting the working copy.
        """
        from open_emotiv.core.builder import update_phase

        bool_fields = {"feedback", "sham"}
        float_fields = {"duration"}
        try:
            if field_name in bool_fields:
                coerced: object = value.strip().lower() in {"true", "1", "yes", "on"}
            elif field_name in float_fields:
                coerced = float(value)
                if coerced <= 0:
                    raise ValueError("duration must be positive")
            elif field_name == "stimuli":
                coerced = json.loads(value) if value.strip() else None
            else:
                coerced = value
            spec = update_phase(self._builder_working(), key, **{field_name: coerced})
        except (ValueError, json.JSONDecodeError) as exc:
            self._status = f"Builder edit rejected: {exc}"
            self.stateChanged.emit()
            return
        self._builder_mutate(spec)

    @Slot(str, str)
    def builderUpdateSpec(self, field_name: str, value: str) -> None:
        from open_emotiv.core.builder import update_spec

        try:
            spec = update_spec(self._builder_working(), **{field_name: value})
        except ValueError as exc:
            self._status = f"Builder edit rejected: {exc}"
            self.stateChanged.emit()
            return
        self._builder_mutate(spec)

    @Slot(result=bool)
    def builderApply(self) -> bool:
        """Make the working copy the active experiment — only when valid."""
        working = self._builder_working()
        errors = working.validate()
        if errors:
            self._status = f"Cannot apply invalid experiment: {errors[0]}"
            self.stateChanged.emit()
            return False
        if self._running:
            self._status = "Stop the session before applying a new experiment"
            self.stateChanged.emit()
            return False
        self.spec = working
        self.feedback = FeedbackController(
            FeedbackConfig(target=FeedbackTarget(working.feedback_target))
        )
        self.reset()
        self._builder_dirty = False
        self._status = f"Applied experiment: {working.name}"
        self.stateChanged.emit()
        self.builderChanged.emit()
        return True

    @Slot(str, result=bool)
    def builderSave(self, path: str) -> bool:
        working = self._builder_working()
        errors = working.validate()
        if errors:
            self._status = f"Cannot save invalid experiment: {errors[0]}"
            self.stateChanged.emit()
            return False
        try:
            working.save(path)
        except OSError as exc:
            self._status = f"Save failed: {exc}"
            self.stateChanged.emit()
            return False
        self._builder_dirty = False
        self._status = f"Saved experiment to {Path(path).name}"
        self.stateChanged.emit()
        self.builderChanged.emit()
        return True

    @Slot(str, result=bool)
    def builderLoadFile(self, path: str) -> bool:
        try:
            spec = ExperimentSpec.load(path)
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            self._status = f"Builder load failed: {exc}"
            self.stateChanged.emit()
            return False
        self._builder_spec = spec
        self._builder_dirty = spec != self.spec
        self.builderChanged.emit()
        self._status = f"Editing: {spec.name}"
        self.stateChanged.emit()
        return True

    # -- experiment design ---------------------------------------------------------

    @Slot(str, result=bool)
    def loadExperiment(self, path: str) -> bool:
        try:
            spec = ExperimentSpec.load(path)
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            self._status = f"Experiment load failed: {exc}"
            self.stateChanged.emit()
            return False
        if self._running:
            self._status = "Stop the session before loading a new experiment"
            self.stateChanged.emit()
            return False
        self.spec = spec
        self.feedback = FeedbackController(
            FeedbackConfig(target=FeedbackTarget(spec.feedback_target))
        )
        self.reset()
        self._status = f"Loaded experiment: {spec.name}"
        self.stateChanged.emit()
        return True

    @Slot(result=str)
    def saveCurrentExperiment(self) -> str:
        out = Path.home() / "Documents" / "open-emotiv" / f"experiment-{int(time.time())}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        self.spec.save(out)
        self._status = f"Experiment design saved to {out}"
        self.stateChanged.emit()
        return str(out)

    # -- open platform integrations ----------------------------------------------

    def api_status(self) -> dict:
        return {
            "running": self._running,
            "completed": self._completed,
            "status": self._status,
            "source": self.source_kind,
            "experiment": self.spec.name,
            "participant": self.participant_id or "anonymous",
            "elapsed": round(self._stream_time, 3),
            "phase": self._phase()[1].key,
            "integrations": {
                "osc": {"enabled": self.osc.enabled, "target": self.osc.target},
                "lsl_outlet": self._lsl_status,
                "api": self.apiEnabled,
            },
        }

    def api_metrics(self) -> dict:
        return {
            "time": round(self._stream_time, 3),
            "attention": self._snapshot.attention,
            "flow": self._snapshot.flow,
            "cognitive_load": self._snapshot.cognitive_load,
            "relaxation": self._snapshot.relaxation,
            "signal_quality": self._quality,
            "artifact": self._artifact_report.artifact,
            "reward": round(self._reward, 4),
            "band_power": dict(self._snapshot.band_power),
            "indices": dict(self._snapshot.indices),
        }

    def api_events(self, limit: int) -> list[dict]:
        return list(self._events[-limit:])

    def start_api(self, host: str = "127.0.0.1", port: int = 8765, token: str | None = None):
        """Start the localhost API; returns the server for tests/embedders."""
        from open_emotiv.core.api import EmotivCompanionApiServer

        if self.api_server is not None:
            self.api_server.stop()
        self.api_server = EmotivCompanionApiServer(
            self.api_status,
            self.api_metrics,
            self.api_events,
            self._api_command_queue,
            annotations_provider=lambda: self.annotationModel,
            host=host,
            port=port,
            token=token,
            mobile_page=MOBILE_PAGE,
        )
        self.api_server.start()
        self._status = f"Local API listening on {self.api_server.url}"
        self.stateChanged.emit()
        return self.api_server

    @Slot(result=int)
    def enableLocalApi(self) -> int:
        try:
            return self.start_api().port
        except OSError as exc:
            self._status = f"API startup failed: {exc}"
            self.stateChanged.emit()
            return 0

    @Slot()
    def disableLocalApi(self) -> None:
        if self.api_server is not None:
            self.api_server.stop()
            self.api_server = None
            self._status = "Local API disabled"
            self.stateChanged.emit()

    @Slot(result=bool)
    def enableMobileCompanion(self) -> bool:
        """Pair phones/tablets over the LAN: token-guarded API + web viewer.

        The bind moves from loopback to all interfaces so LAN devices can
        connect; loopback access keeps working. A random bearer token guards
        every data endpoint — the static viewer page carries no data.
        """
        import secrets

        from open_emotiv.core.mobile import lan_ip

        token = secrets.token_urlsafe(24)
        try:
            self.start_api(host="0.0.0.0", token=token)
        except (OSError, ValueError) as exc:
            self._status = f"Mobile companion failed: {exc}"
            self.stateChanged.emit()
            return False
        self._mobile_token = token
        self._mobile_url = f"http://{lan_ip()}:{self.api_server.port}/#token={token}"
        self._status = "Mobile companion live — open the pairing URL on your phone"
        self.stateChanged.emit()
        return True

    @Slot()
    def disableMobileCompanion(self) -> None:
        self._mobile_token = None
        self._mobile_url = ""
        if self.api_server is not None:
            self.api_server.stop()
            self.api_server = None
        self._status = "Mobile companion disabled"
        self.stateChanged.emit()

    @Property(str, notify=stateChanged)
    def mobileCompanionUrl(self) -> str:
        return self._mobile_url

    @Property(bool, notify=stateChanged)
    def mobileCompanionActive(self) -> bool:
        return self._mobile_token is not None

    @Slot(str, int)
    def configureOsc(self, host: str, port: int) -> None:
        self.osc.configure(host, port, enabled=True)
        self._status = f"OSC metrics streaming to {self.osc.target}"
        self.stateChanged.emit()

    @Slot()
    def disableOsc(self) -> None:
        self.osc.enabled = False
        self._status = "OSC streaming disabled"
        self.stateChanged.emit()

    @Slot(result=bool)
    def enableLSLOutlets(self) -> bool:
        try:
            self._lsl_eeg_outlet = LSLEegOutlet(self.config.sampling_rate)
            self._lsl_metrics_outlet = LSLMetricsOutlet()
        except RuntimeError as exc:
            self._lsl_status = "unavailable"
            self._status = f"LSL outlets: {exc}"
            self.stateChanged.emit()
            return False
        self._lsl_status = "streaming"
        self._status = "LSL EEG and metric outlets streaming"
        self.stateChanged.emit()
        return True

    @Slot()
    def disableLSLOutlets(self) -> None:
        self._lsl_eeg_outlet = None
        self._lsl_metrics_outlet = None
        self._lsl_status = "disabled"
        self._status = "LSL outlets disabled"
        self.stateChanged.emit()

    def _drain_api_commands(self) -> None:
        while True:
            try:
                action, payload = self._api_command_queue.get_nowait()
            except queue.Empty:
                return
            if action == "session/start":
                self.startExperiment()
            elif action == "session/stop":
                self.stop()
            elif action == "annotation":
                when = float(payload.get("time", self._stream_time))
                self.addAnnotationAt(
                    when,
                    str(payload.get("label", "api annotation")),
                    str(payload.get("kind", "note")),
                )
            elif action == "annotation/remove":
                self.removeAnnotation(int(payload.get("index", -1)))
            elif action == "marker":
                self._events.append(
                    {
                        "time": round(self._stream_time, 3),
                        "type": "marker",
                        "phase": self._phase()[1].key,
                        "label": str(payload.get("label", "external_marker")),
                        "payload": payload,
                    }
                )

    # -- hardware ----------------------------------------------------------------

    @Slot()
    def connectCortex(self) -> None:
        if self._running:
            self._status = "Stop the session before connecting hardware"
            self.stateChanged.emit()
            return
        try:
            if self.cortex_stream is None:
                self.cortex_stream = CortexStream(self.config)
            self.cortex_stream.connect()
            self.source_kind = "cortex"
            self.cortex_status = self.cortex_stream.status
            self.cortex_error = ""
            self._status = (
                f"Live Emotiv hardware connected — {self.cortex_stream.client.headset.headset_id}"
            )
        except CortexError as exc:
            self.cortex_error = str(exc)
            self.cortex_status = "error"
            self._status = f"Cortex: {exc}"
        self.stateChanged.emit()

    @Slot()
    def useReplay(self) -> None:
        if self._running:
            return
        self.source_kind = "replay"
        self._status = "Using STEW replay source"
        self.stateChanged.emit()

    def _read_source(self) -> np.ndarray:
        if self.source_kind == "cortex" and self.cortex_stream is not None:
            return self.cortex_stream.read()
        return self.source.read()

    def _reset_sources(self) -> None:
        self.source.reset()
        # Cortex streams are live: no reset possible, buffer restarts fresh.

    # -- session control -----------------------------------------------------------

    @Slot()
    def startExperiment(self) -> None:
        if self._running or self._completed:
            return
        self._running = True
        label = (
            "live Emotiv hardware" if self.source_kind == "cortex" else "STEW Emotiv EPOC replay"
        )
        self._status = f"Streaming {label} — 14 channels · 128 Hz"
        if self._phase_index < 0:
            self._update_phase(force=True)
        self.timer.start()
        self.stateChanged.emit()

    @Slot()
    def startDemo(self) -> None:
        self.startExperiment()

    @Slot()
    def stop(self) -> None:
        if not self._running:
            return
        self.timer.stop()
        self._running = False
        self._status = "Paused — experiment data retained"
        self.stateChanged.emit()
        self.metricsChanged.emit()

    @Slot()
    def reset(self) -> None:
        self.stop()
        self._reset_sources()
        self.filter.reset()
        self.buffer = RingBuffer(self.config.sampling_rate * 32, len(CHANNELS))
        target = self.feedback.config.target
        self.feedback = FeedbackController(FeedbackConfig(target=target))
        self._artifact_report = ArtifactReport()
        review_png = self._review_png  # review of the last session survives reset
        review = self._review
        # longitudinal state is cross-session history — it never describes the
        # session being reset, so it survives too
        longitudinal_rows = self._longitudinal_rows
        longitudinal_sessions = self._longitudinal_sessions
        cohort_rows = self._cohort_rows
        self._init_state()
        self._review_png, self._review = review_png, review
        self._longitudinal_rows = longitudinal_rows
        self._longitudinal_sessions = longitudinal_sessions
        self._cohort_rows = cohort_rows
        if self.task:
            self.task.reset()
        self.metricsChanged.emit()
        self.stateChanged.emit()

    def timing_statistics(self) -> dict[str, float]:
        """Acquisition timing quality: cadence jitter and wall-vs-stream drift.

        Jitter is the deviation of real tick intervals from the ideal chunk
        cadence. Drift is how far wall-clock elapsed time has diverged from
        nominal stream time — a direct measure of realtime scheduling debt.
        """
        if len(self._tick_wall_times) < 3:
            return {}
        times = np.asarray(self._tick_wall_times)
        intervals = np.diff(times) * 1000.0
        ideal_ms = self.config.chunk_size / self.config.sampling_rate * 1000.0
        jitter = intervals - ideal_ms
        wall_elapsed = times[-1] - times[0]
        stream_elapsed = (len(times) - 1) * ideal_ms / 1000.0
        return {
            "chunks": int(len(times)),
            "ideal_interval_ms": round(ideal_ms, 3),
            "mean_interval_ms": round(float(intervals.mean()), 3),
            "jitter_std_ms": round(float(jitter.std()), 3),
            "jitter_max_ms": round(float(np.abs(jitter).max()), 3),
            "drift_ms": round(float((wall_elapsed - stream_elapsed) * 1000.0), 1),
        }

    @Slot()
    def refreshVisuals(self) -> None:
        """Re-render matplotlib figures after a theme change."""
        if self._snapshot is not None and len(self._raw_chunks) > 1:
            png = render_brain_png(
                self._viz_channel_power(),
                self._snapshot.attention,
                self._snapshot.flow,
                dark=self._figure_dark(),
                azim=self._viz_azim,
                elev=self._viz_elev,
                band=self._viz_band,
            )
            self.provider.update_png(png)
            spectrogram = render_spectrogram_png(
                self.buffer.window(self.config.sampling_rate * 30).T,
                self.config.sampling_rate,
                CHANNELS,
                dark=self._figure_dark(),
            )
            if spectrogram:
                self.provider.update_spectrogram_png(spectrogram)
            self._brain_version += 1
            self._spectrogram_version += 1
            self.brainUpdated.emit()
        if self._review_png and self._metric_rows:
            self._review_png = render_review_png(
                self._metric_rows, self._events, dark=self._figure_dark()
            )
            if self._review_png:
                self.provider.update_review_png(self._review_png)
                self.reviewUpdated.emit()

    # -- export ------------------------------------------------------------------

    @Slot(result=str)
    def exportSession(self) -> str:
        out_dir = Path.home() / "Documents" / "open-emotiv"
        if self.participant_id:
            out_dir = out_dir / self.participant_id
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = out_dir / f"neurofeedback-experiment-{int(time.time())}"
        raw = np.concatenate(self._raw_chunks, axis=0) if self._raw_chunks else np.empty((0, 14))
        np.savez_compressed(
            f"{stem}.npz",
            eeg=raw.astype(np.float32),
            sampling_rate=np.array(self.config.sampling_rate, dtype=np.int32),
            channels=np.array(CHANNELS),
        )
        events = list(self._events)
        if len(self.annotations):
            events = events + self.annotations.to_events()
            self.annotations.save(f"{stem}-annotations.json")
        write_metrics_csv(f"{stem}-metrics.csv", self._metric_rows)
        write_events_tsv(f"{stem}-events.tsv", events)
        write_channels_tsv(f"{stem}-channels.tsv")
        write_dataset_description(out_dir / "dataset_description.json")
        edf_file = ""
        try:
            write_edf(f"{stem}.edf", raw, self.config.sampling_rate)
            edf_file = f"{stem.name}.edf"
        except ValueError:
            pass
        motion_file = ""
        if self._motion_rows:
            width = max(len(row["values"]) for row in self._motion_rows)
            motion_rows = []
            for row in self._motion_rows:
                values = list(row["values"]) + [""] * (width - len(row["values"]))
                columns = {f"m{index}": value for index, value in enumerate(values)}
                motion_rows.append({"time": row["time"], **columns})
            write_metrics_csv(f"{stem}-motion.csv", motion_rows)
            motion_file = f"{stem.name}-motion.csv"

        erp_rows, erp_png = self._compute_erp_analysis()
        erp_file = ""
        erp_png_file = ""
        if erp_rows:
            write_metrics_csv(f"{stem}-erp.csv", erp_rows)
            erp_file = f"{stem.name}-erp.csv"
        if erp_png:
            Path(f"{stem}-erp.png").write_bytes(erp_png)
            erp_png_file = f"{stem.name}-erp.png"

        spectral_rows, psd_png, coherence_png = self._compute_spectral_analysis()
        psd_file = ""
        psd_png_file = ""
        coherence_file = ""
        coherence_png_file = ""
        if spectral_rows:
            write_metrics_csv(f"{stem}-alphapeaks.csv", spectral_rows)
            if self._raw_chunks:
                raw_t = np.concatenate(self._raw_chunks, axis=0).T
                psd = compute_psds(raw_t, self.config.sampling_rate, CHANNELS)
                psd_rows = []
                for fi, f in enumerate(psd.freqs):
                    if f > 45.0:
                        continue
                    row = {"hz": round(float(f), 3)}
                    for i, ch in enumerate(CHANNELS):
                        row[ch] = round(float(psd.psds[i][fi]), 6)
                    psd_rows.append(row)
                write_metrics_csv(f"{stem}-psd.csv", psd_rows)
                psd_file = f"{stem.name}-psd.csv"
                coherence = compute_coherence(
                    raw_t, self.config.sampling_rate, CHANNELS, band="alpha"
                )
                coherence_rows = [
                    {
                        "pair": f"{CHANNELS[i]}-{CHANNELS[j]}",
                        "alpha_coherence": round(float(coherence.matrix[i][j]), 4),
                    }
                    for i in range(len(CHANNELS))
                    for j in range(i + 1, len(CHANNELS))
                ]
                write_metrics_csv(f"{stem}-coherence.csv", coherence_rows)
                coherence_file = f"{stem.name}-coherence.csv"
        if psd_png:
            Path(f"{stem}-psd.png").write_bytes(psd_png)
            psd_png_file = f"{stem.name}-psd.png"
        if coherence_png:
            Path(f"{stem}-coherence.png").write_bytes(coherence_png)
            coherence_png_file = f"{stem.name}-coherence.png"

        responses = stimulus_responses(self._metric_rows, events)
        response_rows = response_summary_rows(responses)
        comparison_rows = compare_variants(responses) if responses["per_variant"] else []
        compare_png = b""
        if comparison_rows:
            compare_png = render_comparison_png(comparison_rows, dark=self._figure_dark())
        response_file = ""
        compare_file = ""
        if response_rows:
            write_metrics_csv(f"{stem}-responses.csv", response_rows)
            response_file = f"{stem.name}-responses.csv"
        if compare_png:
            Path(f"{stem}-compare.png").write_bytes(compare_png)
            compare_file = f"{stem.name}-compare.png"

        statistics = session_statistics(self._metric_rows, events)
        insights = self._insights or generate_session_insights(
            self._metric_rows, events, self.task.summary() if self.task else {}
        )
        review = compute_review(self._metric_rows, events, self.task.summary() if self.task else {})
        review_png = render_review_png(self._metric_rows, events, dark=self._figure_dark())
        if review_png:
            Path(f"{stem}-review.png").write_bytes(review_png)
        payload = {
            "elapsed_seconds": round(self.elapsed, 3),
            "sampling_rate": self.config.sampling_rate,
            "channels": CHANNELS,
            "participant": self.participant_id or "anonymous",
            "experiment": self.spec.to_dict(),
            "source": {
                "kind": "live Emotiv Cortex"
                if self.source_kind == "cortex"
                else "STEW real-data replay",
                "device": "Emotiv EPOC",
                "subject": None if self.source_kind == "cortex" else 12,
                "license": None if self.source_kind == "cortex" else "CC BY 4.0",
                "contingent_feedback": self.source_kind == "cortex",
            },
            "events": events,
            "timing": self.timing_statistics(),
            "baseline": self._baseline,
            "feedback": {
                "target": self.feedback.config.target.value,
                "baseline_normalised": self.feedback.baseline_ready,
                "sham_phases": [p.key for p in self.spec.phases if p.sham],
            },
            "task": self.task.summary() if self.task else {},
            "statistics": statistics,
            "insights": insights,
            "review": review,
            "metrics": self._metric_rows,
            "arrays_file": f"{stem.name}.npz",
            "edf_file": edf_file,
            "motion_file": motion_file,
            "motion_samples": len(self._motion_rows),
            "erp_file": erp_file,
            "erp_png_file": erp_png_file,
            "erp_summary": erp_rows,
            "alpha_peak_file": f"{stem.name}-alphapeaks.csv" if spectral_rows else "",
            "psd_file": psd_file,
            "psd_png_file": psd_png_file,
            "coherence_file": coherence_file,
            "coherence_png_file": coherence_png_file,
            "alpha_peaks": spectral_rows,
            "annotations": len(self.annotations),
            "responses": responses,
            "comparison": comparison_rows,
            "responses_file": response_file,
            "compare_file": compare_file,
            "export_formats": ["json", "npz", "csv", "tsv", "edf", "png"],
        }
        path = Path(f"{stem}.json")
        path.write_text(json.dumps(payload, indent=2))
        exported = [
            path,
            Path(f"{stem}.npz"),
            Path(f"{stem}-metrics.csv"),
            Path(f"{stem}-events.tsv"),
            Path(f"{stem}-channels.tsv"),
            Path(f"{stem}-review.png"),
        ]
        if edf_file:
            exported.append(Path(f"{stem}.edf"))
        if motion_file:
            exported.append(Path(f"{stem}-motion.csv"))
        if spectral_rows:
            exported.append(Path(f"{stem}-alphapeaks.csv"))
        if psd_file:
            exported.append(Path(f"{stem}-psd.csv"))
        if psd_png_file:
            exported.append(Path(f"{stem}-psd.png"))
        if coherence_file:
            exported.append(Path(f"{stem}-coherence.csv"))
        if coherence_png_file:
            exported.append(Path(f"{stem}-coherence.png"))
        if erp_file:
            exported.append(Path(f"{stem}-erp.csv"))
        if erp_png_file:
            exported.append(Path(f"{stem}-erp.png"))
        if len(self.annotations):
            exported.append(Path(f"{stem}-annotations.json"))
        if response_file:
            exported.append(Path(f"{stem}-responses.csv"))
        if compare_file:
            exported.append(Path(f"{stem}-compare.png"))
        self._last_export_files = [candidate for candidate in exported if candidate.is_file()]
        self._last_export_session_id = stem.name
        if self.participant_id:
            self.registry.record_session(self.participant_id, path.name)
            self.studyChanged.emit()
        self._refresh_longitudinal()
        try:
            from open_emotiv.core.report import write_report

            report_path = write_report(path)
            self._last_export_files.append(report_path)
        except (OSError, ValueError, KeyError):
            pass  # the report is a convenience artefact, never a reason to fail export
        self._status = f"Exported experiment to {path}"
        self.stateChanged.emit()
        return str(path)

    @Slot(result=str)
    def publishLastExport(self) -> str:
        """Publish the most recent export into the user-controlled open cloud folder."""
        if not self._last_export_files:
            self._status = "Export a session before publishing"
            self.stateChanged.emit()
            return ""
        try:
            published = LocalCloudStore().publish(
                self._last_export_files, session_id=self._last_export_session_id
            )
        except (OSError, ValueError) as exc:
            self._status = f"Open cloud publish failed: {exc}"
            self.stateChanged.emit()
            return ""
        self._status = f"Published session to open cloud folder: {published['path']}"
        self.stateChanged.emit()
        return str(published["path"])

    @Slot(str, str)
    def configureHub(self, url: str, token: str) -> None:
        from open_emotiv.core.hub import save_hub_config

        save_hub_config(url, token)
        self._hub_url = url.strip()
        self._hub_token = token.strip()
        self._status = "Team server configuration saved"
        self.stateChanged.emit()

    @Property(str, notify=stateChanged)
    def hubUrl(self) -> str:
        return self._hub_url

    @Property(bool, notify=stateChanged)
    def hubConfigured(self) -> bool:
        return bool(self._hub_url and self._hub_token)

    @Slot(result=str)
    def publishToHub(self) -> str:
        """Upload the most recent export to the configured self-hosted team server."""
        if not self.hubConfigured:
            self._status = "Configure the team server first — url and member token"
            self.stateChanged.emit()
            return ""
        if not self._last_export_files:
            self._status = "Export a session before publishing"
            self.stateChanged.emit()
            return ""
        session_json = next((f for f in self._last_export_files if str(f).endswith(".json")), None)
        if session_json is None:
            self._status = "No session export json among the last export files"
            self.stateChanged.emit()
            return ""
        from open_emotiv.core.hub import HubClient, HubError

        try:
            record = HubClient(self._hub_url, self._hub_token).publish_session(session_json)
        except HubError as exc:
            self._status = f"Hub publish failed: {exc}"
            self.stateChanged.emit()
            return ""
        self._status = f"Published session to team server — archive id {record.get('id', '?')}"
        self.stateChanged.emit()
        return str(record.get("id", ""))

    @Slot(result=bool)
    def enableHubLiveRelay(self) -> bool:
        """Publish live session state to the hub so companions work anywhere.

        The hub becomes the rendezvous: the phone no longer needs to share
        the LAN — it connects to the hub from anywhere, and commands flow
        back through the same queue the LAN API uses.
        """
        if not self.hubConfigured:
            self._status = "Configure the team server first — url and member token"
            self.stateChanged.emit()
            return False
        from open_emotiv.core.hub import HubClient, HubError, save_hub_config
        from open_emotiv.core.hubrelay import HubRelay

        client = HubClient(self._hub_url, self._hub_token, timeout=5.0)
        # No pre-flight health check: the worker thread owns all network I/O
        # and degrades gracefully — a hub outage must never block the GUI.
        if self._hub_relay is not None:
            self._hub_relay.stop()
        self._hub_relay = HubRelay(client, self._api_command_queue)
        self._hub_relay.start()
        self.hub_relay_timer.start()
        self._hub_live = True
        try:
            save_hub_config(self._hub_url, self._hub_token, live=True)
        except (OSError, HubError):
            pass  # persistence is a convenience; the relay itself already runs
        self._status = "Live relay active — companions can connect from anywhere"
        self.stateChanged.emit()
        return True

    @Slot()
    def disableHubLiveRelay(self) -> None:
        self.hub_relay_timer.stop()
        if self._hub_relay is not None:
            self._hub_relay.stop()
            self._hub_relay = None
        self._hub_live = False
        from open_emotiv.core.hub import save_hub_config

        try:
            save_hub_config(self._hub_url, self._hub_token, live=False)
        except OSError:
            pass
        self._status = "Live relay disabled — companion access returns to LAN-only"
        self.stateChanged.emit()

    @Property(bool, notify=stateChanged)
    def hubLiveActive(self) -> bool:
        return self._hub_relay is not None and self._hub_relay.running

    def _update_hub_relay(self) -> None:
        """Feed the relay the same snapshot the local API serves.

        Publishing must not depend on a running session: remote start is the
        point of the relay, so an idle desktop stays visible to companions.
        """
        if self._hub_relay is not None:
            self._hub_relay.update_snapshot(
                self.api_status(), self.api_metrics(), self.api_events(50)
            )

    def _compute_erp_analysis(self) -> tuple[list[dict], bytes]:
        """In-memory ERP analysis over the current raw recording and events."""
        if not self._raw_chunks:
            return [], b""
        raw = np.concatenate(self._raw_chunks, axis=0)
        events = list(self._events)
        if len(self.annotations):
            events = events + self.annotations.to_events()
        epochable = [
            event
            for event in events
            if event.get("type") in {"stimulus_started", "marker", "annotation"}
            or event.get("value")
            or event.get("label")
        ]
        if not raw.size or not epochable:
            return [], b""
        epoch_set = extract_epochs(raw, self.config.sampling_rate, epochable, channels=CHANNELS)
        if epoch_set.epochs.size == 0:
            return [], b""
        erps = compute_erps(epoch_set, self.config.sampling_rate)
        rows = summarize_erps(erps)
        png = render_erp_png(erps, epoch_set.times, CHANNELS, dark=self._figure_dark())
        return rows, png

    def _compute_spectral_analysis(self) -> tuple[list[dict], bytes, bytes]:
        """PSD explorer + alpha-band coherence over the recorded raw EEG.

        Rows carry per-channel alpha-peak frequencies — the individual alpha
        peak is among the most robust single features in EEG — plus the
        consensus peak. Returns (rows, psd_png, coherence_png).
        """
        if not self._raw_chunks:
            return [], b"", b""
        raw = np.concatenate(self._raw_chunks, axis=0)
        if raw.shape[0] < int(self.config.sampling_rate * 4):
            return [], b"", b""
        data = raw.T  # channel-major for spectral estimation
        rate = self.config.sampling_rate
        psd = compute_psds(data, rate, CHANNELS)
        rows = [
            {
                "channel": ch,
                "alpha_peak_hz": round(psd.alpha_peaks.get(ch, 0.0), 2),
            }
            for ch in CHANNELS
        ]
        rows.append({"channel": "global", "alpha_peak_hz": round(psd.alpha_peak_global, 2)})
        psd_png = render_psd_png(psd, dark=self._figure_dark())
        coherence = compute_coherence(data, rate, CHANNELS, band="alpha")
        coherence_png = render_coherence_png(coherence, dark=self._figure_dark())
        return rows, psd_png, coherence_png

    def _refresh_longitudinal(self) -> None:
        """Rebuild the longitudinal picture for the active participant.

        Resolves the registry's session filenames against the per-participant
        export directory, tolerating missing or moved files — gaps in the
        record must never break the analysis page.
        """
        if not self.participant_id:
            self._longitudinal_rows = []
            self._longitudinal_sessions = 0
            return
        base = Path.home() / "Documents" / "open-emotiv" / self.participant_id
        files = []
        for name in self.registry.session_files(self.participant_id):
            candidate = base / name
            if candidate.exists() and not name.endswith("-annotations.json"):
                files.append(candidate)
        result = analyze_participant(self.participant_id, files)
        self._longitudinal_sessions = len(result.points)
        rows = []
        for trend in result.trends:
            rows.append(
                {
                    "metric": trend.metric.replace("_", " "),
                    "slope": trend.slope,
                    "direction": trend.direction,
                    "r2": trend.r_squared,
                    "meaningful": trend.meaningful,
                    "sessions": trend.sessions,
                }
            )
        self._longitudinal_rows = rows
        if len(result.points) >= 2:
            png = render_longitudinal_png(result, dark=self._figure_dark())
            if png:
                self.provider.update_longitudinal_png(png)

        # Cohort view: same extraction across every registered participant.
        all_results = []
        for participant in self.registry.list_participants():
            base = Path.home() / "Documents" / "open-emotiv" / participant.participant_id
            files = [
                base / name
                for name in self.registry.session_files(participant.participant_id)
                if (base / name).exists() and not name.endswith("-annotations.json")
            ]
            participant_result = analyze_participant(participant.participant_id, files)
            if participant_result.points:
                all_results.append(participant_result)
        cohort = cohort_summary(all_results)
        self._cohort_rows = [
            {
                "metric": metric.replace("_", " "),
                "participants": row["participants"],
                "slope_mean": row["slope_mean"],
                "rising": row["rising"],
                "falling": row["falling"],
            }
            for metric, row in cohort.items()
        ]

    # -- review / analysis -----------------------------------------------------

    @Property(bool, notify=reviewUpdated)
    def reviewReady(self) -> bool:
        return bool(self._review)

    @Property(int, notify=reviewUpdated)
    def reviewVersion(self) -> int:
        return 1 if self._review else 0

    @Property(list, notify=reviewUpdated)
    def reviewModel(self) -> list[dict[str, object]]:
        rows = []
        phases = self._review.get("statistics", {}).get("phases", {})
        contrasts = self._review.get("statistics", {}).get("attention_contrast", {})
        effects = self._review.get("statistics", {}).get("attention_effect_sizes", {})
        performance = self._review.get("task_performance", {})
        for phase, summary in phases.items():
            att = summary.get("attention", {})
            rows.append(
                {
                    "phase": phase.replace("_", " "),
                    "attention": att.get("mean", 0.0),
                    "flow": summary.get("flow", {}).get("mean", 0.0),
                    "load": summary.get("cognitive_load", {}).get("mean", 0.0),
                    "quality": summary.get("signal_quality", 0.0),
                    "change": contrasts.get(phase, {}).get("mean_change", 0.0),
                    "effect": effects.get(phase, 0.0),
                    "hits": performance.get(phase, {}).get("hits", 0),
                    "misses": performance.get(phase, {}).get("misses", 0),
                    "rt": performance.get(phase, {}).get("mean_reaction_ms", 0.0),
                }
            )
        return rows

    @Property(list, notify=reviewUpdated)
    def insightModel(self) -> list[dict[str, object]]:
        metrics = self._insights.get("performance_metrics", {})
        labels = {
            "attention": "Attention",
            "engagement": "Engagement",
            "interest": "Interest",
            "excitement": "Excitement",
            "stress": "Stress",
            "relaxation": "Relaxation",
        }
        return [
            {"key": key, "label": labels.get(key, key.title()), "value": value}
            for key, value in metrics.items()
        ]

    @Property(list, notify=reviewUpdated)
    def insightSummary(self) -> list[str]:
        return list(self._insights.get("summary", []))

    @Property(str, notify=reviewUpdated)
    def insightMethod(self) -> str:
        return str(self._insights.get("method", ""))

    @Property(bool, notify=reviewUpdated)
    def erpReady(self) -> bool:
        return bool(self._erp_rows)

    @Property(int, notify=reviewUpdated)
    def erpVersion(self) -> int:
        return len(self._erp_rows)

    @Property(list, notify=reviewUpdated)
    def erpModel(self) -> list[dict[str, object]]:
        return list(self._erp_rows)

    @Property(bool, notify=reviewUpdated)
    def spectralReady(self) -> bool:
        return bool(self._spectral_rows)

    @Property(int, notify=reviewUpdated)
    def spectralVersion(self) -> int:
        return len(self._spectral_rows)

    @Property(list, notify=reviewUpdated)
    def alphaPeakModel(self) -> list[dict[str, object]]:
        return list(self._spectral_rows)

    @Property(bool, notify=reviewUpdated)
    def longitudinalReady(self) -> bool:
        return self._longitudinal_sessions >= 2

    @Property(int, notify=reviewUpdated)
    def longitudinalSessions(self) -> int:
        return self._longitudinal_sessions

    @Property(list, notify=reviewUpdated)
    def longitudinalModel(self) -> list[dict[str, object]]:
        return list(self._longitudinal_rows)

    @Property(list, notify=reviewUpdated)
    def cohortModel(self) -> list[dict[str, object]]:
        return list(self._cohort_rows)

    @Property(bool, notify=reviewUpdated)
    def responsesReady(self) -> bool:
        return bool(self._response_rows)

    @Property(int, notify=reviewUpdated)
    def responsesVersion(self) -> int:
        return len(self._response_rows)

    @Property(list, notify=reviewUpdated)
    def responseModel(self) -> list[dict[str, object]]:
        return list(self._response_rows)

    @Property(list, notify=reviewUpdated)
    def comparisonModel(self) -> list[dict[str, object]]:
        return list(self._comparison_rows)

    @Property(list, notify=reviewUpdated)
    def reviewInsights(self) -> list[str]:
        insights = []
        stats = self._review.get("statistics", {})
        effects = stats.get("attention_effect_sizes", {})
        for phase, d in effects.items():
            direction = "higher" if d > 0 else "lower"
            magnitude = "large" if abs(d) > 0.8 else "moderate" if abs(d) > 0.5 else "small"
            insights.append(
                f"Attention was {direction} during {phase.replace('_', ' ')} vs baseline "
                f"(d = {d:+.2f}, {magnitude} effect)."
            )
        behavior = stats.get("behavior_physiology", {})
        if "attention_vs_reaction_ms" in behavior:
            r = behavior["attention_vs_reaction_ms"]
            insights.append(
                f"Attention–reaction-time correlation: r = {r:+.2f} "
                f"across {behavior['hit_count']} hits."
            )
        if not insights:
            insights.append("Complete a session and export to populate the statistical review.")
        return insights

    # -- internal state machine -------------------------------------------------

    def _update_phase(self, force: bool = False, at_time: float | None = None) -> None:
        event_time = self._stream_time if at_time is None else at_time
        index, phase, _phase_elapsed, _progress = self.spec.phase_at(event_time)
        if not force and index == self._phase_index:
            return
        if self._phase_index == 0 and not self._baseline:
            self._finish_baseline()
        self._phase_index = index
        if self.source_kind == "replay":
            self.source.set_condition(phase.condition)
        self.filter.reset()
        # Fresh task instance per phase for clean per-phase performance measures.
        self.task = create_task(phase.task) if phase.task != "none" else None
        # Stimulus presentation plan for media-exposure phases.
        try:
            sequence = load_stimulus_source(getattr(phase, "stimuli", None))
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            sequence = None
            self._status = f"Stimulus set rejected: {exc}"
        self.presenter = None
        if sequence is not None:
            participant_index = len(self.registry.list_participants())
            if self.participant_id:
                ids = [p.participant_id for p in self.registry.list_participants()]
                in_registry = self.participant_id in ids
                participant_index = ids.index(self.participant_id) if in_registry else 0
            self.presenter = StimulusPresenter(sequence, participant_index=participant_index)
        # Sham feedback: preload a trajectory replayed from earlier contingent blocks.
        if phase.sham and self._sham_memory:
            self.feedback.load_sham_trajectory(list(self._sham_memory))
        else:
            self.feedback.clear_sham()
        self._events.append(
            {
                "time": round(event_time, 3),
                "type": "phase_started",
                "phase": phase.key,
                "title": phase.title,
                "condition": phase.condition,
                "feedback": phase.feedback,
                "sham": phase.sham,
                "task": phase.task,
            }
        )
        self.stateChanged.emit()

    def _finish_baseline(self) -> None:
        self._baseline = {
            key: round(float(np.mean(values)), 2)
            for key, values in self._baseline_values.items()
            if values
        }
        feedback_stats = self.feedback.finish_baseline()
        if self._baseline:
            self._events.append(
                {
                    "time": round(self._stream_time, 3),
                    "type": "baseline_ready",
                    **self._baseline,
                    "feedback_mean": feedback_stats.get("mean", 0.0),
                    "feedback_std": feedback_stats.get("std", 0.0),
                }
            )

    @Slot()
    def respondTarget(self) -> None:
        if not self._running or not self._task_active or not self.task:
            return
        result = self.task.respond()
        if result.get("outcome") == "inactive":
            return
        result["time"] = round(self._stream_time, 3)
        result["phase"] = self._phase()[1].key
        self._events.append(result)
        self.stateChanged.emit()

    def _finish_experiment(self) -> None:
        self.timer.stop()
        self._running = False
        self._completed = True
        self._task_active = False
        self._events.append({"time": round(self._stream_time, 3), "type": "experiment_complete"})
        # Build the review in-memory so the Analysis page works before export.
        self._review = compute_review(
            self._metric_rows, self._events, self.task.summary() if self.task else {}
        )
        self._insights = generate_session_insights(
            self._metric_rows, self._events, self.task.summary() if self.task else {}
        )
        self._review_png = render_review_png(
            self._metric_rows, self._events, dark=self._figure_dark()
        )
        if self._review_png:
            self.provider.update_review_png(self._review_png)
        self._erp_rows, erp_png = self._compute_erp_analysis()
        if erp_png:
            self.provider.update_erp_png(erp_png)
        self._spectral_rows, psd_png, coherence_png = self._compute_spectral_analysis()
        if psd_png:
            self.provider.update_psd_png(psd_png)
        if coherence_png:
            self.provider.update_coherence_png(coherence_png)
        responses = stimulus_responses(self._metric_rows, self._events)
        self._response_rows = response_summary_rows(responses)
        self._comparison_rows = compare_variants(responses) if responses["per_variant"] else []
        if self._comparison_rows:
            compare_png = render_comparison_png(self._comparison_rows, dark=self._figure_dark())
            if compare_png:
                self.provider.update_compare_png(compare_png)
        self.reviewUpdated.emit()
        self._status = "Experiment complete — review the analysis or export"
        self.stateChanged.emit()

    def _viz_channel_power(self) -> dict[str, float]:
        """Channel-power mapping for the 3D view, band-decomposed when selected."""
        if self._viz_band and self._viz_band in self._snapshot.channel_band_power:
            return dict(self._snapshot.channel_band_power[self._viz_band])
        return dict(self._snapshot.channel_power)

    def _render_brain_views(self, include_spectrogram: bool = False) -> None:
        if self._snapshot is None:
            return
        png = render_brain_png(
            self._viz_channel_power(),
            self._snapshot.attention,
            self._snapshot.flow,
            dark=self._figure_dark(),
            azim=self._viz_azim,
            elev=self._viz_elev,
            band=self._viz_band,
        )
        self.provider.update_png(png)
        if include_spectrogram:
            spectrogram = render_spectrogram_png(
                self.buffer.window(self.config.sampling_rate * 30).T,
                self.config.sampling_rate,
                CHANNELS,
                dark=self._figure_dark(),
            )
            if spectrogram:
                self.provider.update_spectrogram_png(spectrogram)
            self._spectrogram_version += 1
        self._brain_version += 1
        self.brainUpdated.emit()

    # -- 3D visualization state -------------------------------------------------

    @Property(str, notify=stateChanged)
    def vizBand(self) -> str:
        return self._viz_band or "composite"

    @Property(float, notify=stateChanged)
    def vizAzim(self) -> float:
        return self._viz_azim

    @Property(float, notify=stateChanged)
    def vizElev(self) -> float:
        return self._viz_elev

    @Slot(str)
    def setVizBand(self, band: str) -> None:
        """Switch the 3D view between composite engagement and single bands."""
        band = band.strip().lower()
        if band in {"", "composite"}:
            self._viz_band = ""
        elif band in {"delta", "theta", "alpha", "beta", "gamma"}:
            self._viz_band = band
        else:
            return
        self._render_brain_views()
        self.stateChanged.emit()

    @Slot(float, float)
    def rotateViz(self, delta_azim: float, delta_elev: float) -> None:
        """Rotate the 3D scalp mesh — the interactive BrainViz surface."""
        self._viz_azim = (self._viz_azim + delta_azim) % 360.0
        self._viz_elev = float(np.clip(self._viz_elev + delta_elev, -85.0, 85.0))
        self._render_brain_views()
        self.stateChanged.emit()

    def _figure_dark(self) -> bool:
        return self._theme is None or self._theme.mode == "dark"

    def _tick(self) -> None:
        if self._completed:
            return
        self._drain_api_commands()
        now = time.monotonic()
        if self._session_wall_start is None:
            self._session_wall_start = now
        self._tick_wall_times.append(now)
        if len(self._tick_wall_times) > 4800:
            del self._tick_wall_times[: len(self._tick_wall_times) - 4800]
        dt = self.config.chunk_size / self.config.sampling_rate
        self._update_phase(at_time=self._stream_time + dt)
        raw_chunk = self._read_source()
        self._raw_chunks.append(raw_chunk.copy())
        if self.source_kind == "cortex" and self.cortex_stream is not None:
            self._motion_rows.extend(self.cortex_stream.read_motion_rows())
        chunk = self.filter.process(raw_chunk)
        self.buffer.append(chunk)
        if self._lsl_eeg_outlet is not None:
            try:
                self._lsl_eeg_outlet.push_chunk(chunk)
            except Exception:
                self._lsl_eeg_outlet = None
                self._lsl_status = "error"
        self._stream_time += len(chunk) / self.config.sampling_rate
        window = self.buffer.window(self.config.sampling_rate * 4)
        self._artifact_report = detect_artifacts(window, self.config.sampling_rate)
        self._quality = self._artifact_report.quality
        clean = robust_clip(window)
        self._snapshot = compute_metrics(clean, self.config.sampling_rate)
        index, phase, phase_elapsed, _progress = self.spec.phase_at(self._stream_time)
        if phase.key == "baseline" and phase_elapsed >= 5.0:
            self._baseline_values["attention"].append(self._snapshot.attention)
            self._baseline_values["flow"].append(self._snapshot.flow)
            self.feedback.push_baseline_sample(
                metric_for_target(self._snapshot, self.feedback.config.target)
            )
        elif phase.key != "baseline" and not self._baseline and self._baseline_values["attention"]:
            self._finish_baseline()

        # Closed-loop feedback update.
        driving = metric_for_target(self._snapshot, self.feedback.config.target)
        fb_state = self.feedback.update(
            driving,
            artifact=self._artifact_report.artifact,
            feedback_enabled=phase.feedback,
        )
        self._reward = fb_state.reward
        self._feedback_gated = fb_state.gated
        try:
            self.osc.send_metrics(self._snapshot, self._quality, self._reward)
            if self._lsl_metrics_outlet is not None:
                self._lsl_metrics_outlet.push(self._snapshot, self._quality, self._reward)
        except Exception:
            self._lsl_metrics_outlet = None
            if self._lsl_status == "streaming":
                self._lsl_status = "error"
        if phase.feedback and not phase.sham:
            self._sham_memory.append(fb_state.reward)
            if len(self._sham_memory) > 480:
                del self._sham_memory[: len(self._sham_memory) - 480]

        if self.presenter is not None:
            chunk_seconds = len(chunk) / self.config.sampling_rate
            stimulus_events = self.presenter.advance(chunk_seconds, self._running)
            for event in stimulus_events:
                event["time"] = round(self._stream_time, 3)
                event["phase"] = phase.key
                self._events.append(event)
            if stimulus_events:
                self.stateChanged.emit()

        task_active = self.task is not None and self._running
        self._task_active = task_active
        if self.task is not None:
            task_events = self.task.advance(len(chunk) / self.config.sampling_rate, task_active)
            for event in task_events:
                event["time"] = round(self._stream_time, 3)
                event["phase"] = phase.key
                self._events.append(event)
            if task_events:
                self.stateChanged.emit()
        self._record_metrics(index, phase.key, phase_elapsed)
        self._update_series(clean)
        self._append_history(self._snapshot.attention, self._attention_history)
        self._append_history(self._snapshot.flow, self._flow_history)
        self._tick_count += 1
        if self._tick_count % 8 == 1:
            self._render_brain_views(include_spectrogram=True)
        self.metricsChanged.emit()
        if self._stream_time >= self.spec.total_duration:
            self._finish_experiment()

    def _record_metrics(self, index: int, phase: str, phase_elapsed: float) -> None:
        self._metric_rows.append(
            {
                "time": round(self._stream_time, 3),
                "phase": phase,
                "phase_index": index,
                "phase_elapsed": round(phase_elapsed, 3),
                "attention": self._snapshot.attention,
                "flow": self._snapshot.flow,
                "cognitive_load": self._snapshot.cognitive_load,
                "relaxation": self._snapshot.relaxation,
                "signal_quality": self._quality,
                "artifact": self._artifact_report.artifact,
                "reward": round(self._reward, 4),
                **{f"idx_{k}": v for k, v in self._snapshot.indices.items()},
                **{f"power_{k}": v for k, v in self._snapshot.band_power.items()},
            }
        )

    def _update_series(self, window: np.ndarray) -> None:
        step = max(1, window.shape[1] // 160)
        decimated = window[:, ::step][:, -160:]
        scale = 45.0
        self._series = [
            [round(float(np.clip(v / scale, -1.4, 1.4)), 3) for v in row] for row in decimated
        ]

    @staticmethod
    def _append_history(value: float, target: list[float]) -> None:
        target.append(float(value))
        if len(target) > MAX_HISTORY:
            del target[: len(target) - MAX_HISTORY]
