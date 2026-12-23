"""QML-facing real-data neurofeedback experiment controller."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from emotive_eeg_desktop.core.experiment import PROTOCOL, TOTAL_DURATION, phase_at, phase_model
from emotive_eeg_desktop.core.metrics import MetricsSnapshot, compute_metrics
from emotive_eeg_desktop.core.preprocessing import (
    RealtimeBandpass,
    artifact_fraction,
    robust_clip,
)
from emotive_eeg_desktop.core.replay import ConditionReplay
from emotive_eeg_desktop.core.stream import CHANNELS, RingBuffer, StreamConfig
from emotive_eeg_desktop.core.task import SustainedAttentionTask
from emotive_eeg_desktop.core.viz import render_brain_png

MAX_HISTORY = 180


class SessionController(QObject):
    metricsChanged = Signal()
    stateChanged = Signal()
    brainUpdated = Signal()

    def __init__(self, brain_provider, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.config = StreamConfig()
        self.source = ConditionReplay(self.config)
        self.filter = RealtimeBandpass(len(CHANNELS), self.config.sampling_rate)
        self.buffer = RingBuffer(self.config.sampling_rate * 8, len(CHANNELS))
        self.provider = brain_provider
        self._running = False
        self._completed = False
        self._status = "Ready — start the real-data experiment"
        self._snapshot = self._empty_snapshot()
        self._series = [[0.0] * 160 for _ in CHANNELS]
        self._attention_history: list[float] = []
        self._flow_history: list[float] = []
        self._brain_version = 0
        self._tick_count = 0
        self._stream_time = 0.0
        self._phase_index = -1
        self._baseline_values: dict[str, list[float]] = {"attention": [], "flow": []}
        self._baseline: dict[str, float] = {}
        self._events: list[dict[str, object]] = []
        self._metric_rows: list[dict[str, object]] = []
        self._raw_chunks: list[np.ndarray] = []
        self._quality = 100.0
        self.task = SustainedAttentionTask()
        self._task_active = False
        self.timer = QTimer(self)
        self.timer.setInterval(round(self.config.chunk_size / self.config.sampling_rate * 1000))
        self.timer.timeout.connect(self._tick)

    @staticmethod
    def _empty_snapshot() -> MetricsSnapshot:
        return MetricsSnapshot(0, 0, 0, 0, {}, {name: 0.0 for name in CHANNELS})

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
    def signalQuality(self) -> float:
        return self._quality

    @Property(float, notify=metricsChanged)
    def attentionDelta(self) -> float:
        return round(self._snapshot.attention - self._baseline.get("attention", 0.0), 1)

    @Property(bool, notify=stateChanged)
    def baselineReady(self) -> bool:
        return bool(self._baseline)

    @Property(float, notify=metricsChanged)
    def elapsed(self) -> float:
        return self._stream_time

    @Property(str, notify=stateChanged)
    def phaseTitle(self) -> str:
        return phase_at(self._stream_time)[1].title

    @Property(str, notify=stateChanged)
    def phaseInstruction(self) -> str:
        return phase_at(self._stream_time)[1].instruction

    @Property(float, notify=metricsChanged)
    def phaseProgress(self) -> float:
        return phase_at(self._stream_time)[3]

    @Property(float, notify=metricsChanged)
    def phaseRemaining(self) -> float:
        _i, phase, phase_elapsed, _p = phase_at(self._stream_time)
        return max(0.0, phase.duration - phase_elapsed)

    @Property(list, notify=stateChanged)
    def phaseModel(self) -> list[dict[str, object]]:
        return phase_model(self._stream_time)

    @Property(bool, notify=stateChanged)
    def feedbackMasked(self) -> bool:
        return phase_at(self._stream_time)[1].key == "transfer"

    @Property(bool, notify=stateChanged)
    def taskActive(self) -> bool:
        return self._task_active and self._running

    @Property(str, notify=stateChanged)
    def taskSymbol(self) -> str:
        return self.task.symbol if self._task_active else ""

    @Property(str, notify=stateChanged)
    def taskSummary(self) -> str:
        summary = self.task.summary()
        return (
            f"{summary['hits']}/{summary['targets_presented']} targets · "
            f"{summary['false_alarms']} false alarms"
        )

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
    def brainVersion(self) -> int:
        return self._brain_version

    @Slot()
    def startExperiment(self) -> None:
        if self._running or self._completed:
            return
        self._running = True
        self._status = "Streaming STEW Emotiv EPOC replay — 14 channels · 128 Hz"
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
        self.source.reset()
        self.filter.reset()
        self.buffer = RingBuffer(self.config.sampling_rate * 8, len(CHANNELS))
        self._snapshot = self._empty_snapshot()
        self._series = [[0.0] * 160 for _ in CHANNELS]
        self._attention_history = []
        self._flow_history = []
        self._stream_time = 0.0
        self._phase_index = -1
        self._baseline_values = {"attention": [], "flow": []}
        self._baseline = {}
        self._events = []
        self._metric_rows = []
        self._raw_chunks = []
        self._quality = 100.0
        self.task.reset()
        self._task_active = False
        self._completed = False
        self._status = "Ready — start the real-data experiment"
        self.metricsChanged.emit()
        self.stateChanged.emit()

    @Slot(result=str)
    def exportSession(self) -> str:
        out_dir = Path.home() / "Documents" / "emotive-eeg"
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = out_dir / f"neurofeedback-experiment-{int(time.time())}"
        raw = np.concatenate(self._raw_chunks, axis=0) if self._raw_chunks else np.empty((0, 14))
        np.savez_compressed(
            f"{stem}.npz",
            eeg=raw.astype(np.float32),
            sampling_rate=np.array(self.config.sampling_rate, dtype=np.int32),
            channels=np.array(CHANNELS),
        )
        payload = {
            "elapsed_seconds": round(self.elapsed, 3),
            "sampling_rate": self.config.sampling_rate,
            "channels": CHANNELS,
            "source": {
                "kind": "STEW real-data replay",
                "device": "Emotiv EPOC",
                "subject": 12,
                "license": "CC BY 4.0",
                "contingent_feedback": False,
            },
            "protocol": [phase.__dict__ for phase in PROTOCOL],
            "events": self._events,
            "baseline": self._baseline,
            "task": self.task.summary(),
            "metrics": self._metric_rows,
            "arrays_file": f"{stem.name}.npz",
        }
        path = Path(f"{stem}.json")
        path.write_text(json.dumps(payload, indent=2))
        self._status = f"Exported experiment to {path}"
        self.stateChanged.emit()
        return str(path)

    def _update_phase(self, force: bool = False, at_time: float | None = None) -> None:
        event_time = self._stream_time if at_time is None else at_time
        index, phase, _phase_elapsed, _progress = phase_at(event_time)
        if not force and index == self._phase_index:
            return
        if self._phase_index == 0 and not self._baseline:
            self._finish_baseline()
        self._phase_index = index
        self.source.set_condition(phase.condition)
        self.filter.reset()
        self._events.append(
            {
                "time": round(event_time, 3),
                "type": "phase_started",
                "phase": phase.key,
                "title": phase.title,
                "condition": phase.condition,
                "feedback": phase.feedback,
            }
        )
        self.stateChanged.emit()

    def _finish_baseline(self) -> None:
        self._baseline = {
            key: round(float(np.mean(values)), 2)
            for key, values in self._baseline_values.items()
            if values
        }
        if self._baseline:
            self._events.append(
                {"time": round(self._stream_time, 3), "type": "baseline_ready", **self._baseline}
            )

    @Slot()
    def respondTarget(self) -> None:
        if not self._running or not self._task_active:
            return
        result = self.task.respond()
        if result.get("outcome") == "inactive":
            return
        result["time"] = round(self._stream_time, 3)
        self._events.append(result)
        self.stateChanged.emit()

    def _finish_experiment(self) -> None:
        self.timer.stop()
        self._running = False
        self._completed = True
        self._task_active = False
        self._events.append({"time": round(self._stream_time, 3), "type": "experiment_complete"})
        self._status = "Experiment complete — export the recording"
        self.stateChanged.emit()

    def _tick(self) -> None:
        if self._completed:
            return
        dt = self.config.chunk_size / self.config.sampling_rate
        self._update_phase(at_time=self._stream_time + dt)
        raw_chunk = self.source.read()
        self._raw_chunks.append(raw_chunk.copy())
        chunk = self.filter.process(raw_chunk)
        self.buffer.append(chunk)
        self._stream_time += len(chunk) / self.config.sampling_rate
        window = self.buffer.window(self.config.sampling_rate * 4)
        self._quality = round((1.0 - artifact_fraction(window)) * 100, 1)
        clean = robust_clip(window)
        self._snapshot = compute_metrics(clean, self.config.sampling_rate)
        index, phase, phase_elapsed, _progress = phase_at(self._stream_time)
        if phase.key == "baseline" and phase_elapsed >= 5.0:
            self._baseline_values["attention"].append(self._snapshot.attention)
            self._baseline_values["flow"].append(self._snapshot.flow)
        task_active = phase.key.startswith("feedback") or phase.key == "transfer"
        self._task_active = task_active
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
            png = render_brain_png(
                self._snapshot.channel_power,
                self._snapshot.attention,
                self._snapshot.flow,
            )
            self.provider.update_png(png)
            self._brain_version += 1
            self.brainUpdated.emit()
        self.metricsChanged.emit()
        if self._stream_time >= TOTAL_DURATION:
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
