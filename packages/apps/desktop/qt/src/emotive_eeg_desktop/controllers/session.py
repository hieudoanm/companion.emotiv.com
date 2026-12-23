"""QML-facing real-time neurofeedback session controller."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from emotive_eeg_desktop.core.metrics import MetricsSnapshot, compute_metrics
from emotive_eeg_desktop.core.stream import CHANNELS, RingBuffer, StreamConfig, SyntheticEEG
from emotive_eeg_desktop.core.viz import render_brain_png

MAX_HISTORY = 180


class SessionController(QObject):
    metricsChanged = Signal()
    stateChanged = Signal()
    brainUpdated = Signal()

    def __init__(self, brain_provider, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.config = StreamConfig()
        self.source = SyntheticEEG(self.config)
        self.buffer = RingBuffer(self.config.sampling_rate * 8, len(CHANNELS))
        self.provider = brain_provider
        self._running = False
        self._status = "Ready — start the live demo"
        self._snapshot = self._empty_snapshot()
        self._series = [[0.0] * 160 for _ in CHANNELS]
        self._attention_history: list[float] = []
        self._flow_history: list[float] = []
        self._brain_version = 0
        self._tick_count = 0
        self._started_at: float | None = None
        self._elapsed = 0.0
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._tick)

    @staticmethod
    def _empty_snapshot() -> MetricsSnapshot:
        return MetricsSnapshot(0, 0, 0, 0, {}, {name: 0.0 for name in CHANNELS})

    @Property(bool, notify=stateChanged)
    def running(self) -> bool:
        return self._running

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
    def elapsed(self) -> float:
        if self._running and self._started_at is not None:
            return self._elapsed + time.monotonic() - self._started_at
        return self._elapsed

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
    def startDemo(self) -> None:
        if self._running:
            return
        self._running = True
        self._started_at = time.monotonic()
        for _ in range(32):
            self.buffer.append(self.source.read())
        self._status = "Live synthetic EEG — 14 channels · 128 Hz"
        self.timer.start()
        self.stateChanged.emit()

    @Slot()
    def stop(self) -> None:
        if not self._running:
            return
        self.timer.stop()
        if self._started_at is not None:
            self._elapsed += time.monotonic() - self._started_at
        self._started_at = None
        self._running = False
        self._status = "Paused — session data retained"
        self.stateChanged.emit()
        self.metricsChanged.emit()

    @Slot()
    def reset(self) -> None:
        self.stop()
        self.source = SyntheticEEG(self.config)
        self.buffer = RingBuffer(self.config.sampling_rate * 8, len(CHANNELS))
        self._snapshot = self._empty_snapshot()
        self._series = [[0.0] * 160 for _ in CHANNELS]
        self._attention_history = []
        self._flow_history = []
        self._elapsed = 0.0
        self._status = "Ready — start the live demo"
        self.metricsChanged.emit()

    @Slot(result=str)
    def exportSession(self) -> str:
        out_dir = Path.home() / "Documents" / "emotive-eeg"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"neurofeedback-session-{int(time.time())}.json"
        payload = {
            "elapsed_seconds": round(self.elapsed, 2),
            "sampling_rate": self.config.sampling_rate,
            "channels": CHANNELS,
            "attention": self._attention_history,
            "flow": self._flow_history,
            "latest": {
                "attention": self._snapshot.attention,
                "flow": self._snapshot.flow,
                "cognitive_load": self._snapshot.cognitive_load,
                "relaxation": self._snapshot.relaxation,
                "band_power": self._snapshot.band_power,
            },
        }
        path.write_text(json.dumps(payload, indent=2))
        self._status = f"Exported session to {path}"
        self.stateChanged.emit()
        return str(path)

    def _tick(self) -> None:
        chunk = self.source.read()
        if len(chunk):
            self.buffer.append(chunk)
        self._tick_count += 1
        window = self.buffer.window(self.config.sampling_rate * 4)
        self._snapshot = compute_metrics(window, self.config.sampling_rate)
        self._update_series(window)
        self._append_history(self._snapshot.attention, self._attention_history)
        self._append_history(self._snapshot.flow, self._flow_history)
        if self._tick_count % 10 == 1:
            png = render_brain_png(
                self._snapshot.channel_power,
                self._snapshot.attention,
                self._snapshot.flow,
            )
            self.provider.update_png(png)
            self._brain_version += 1
            self.brainUpdated.emit()
        self.metricsChanged.emit()

    def _update_series(self, window: np.ndarray) -> None:
        step = max(1, window.shape[1] // 160)
        decimated = window[:, ::step][:, -160:]
        scale = 35.0
        self._series = [
            [round(float(np.clip(v / scale, -1.4, 1.4)), 3) for v in row] for row in decimated
        ]

    @staticmethod
    def _append_history(value: float, target: list[float]) -> None:
        target.append(float(value))
        if len(target) > MAX_HISTORY:
            del target[: len(target) - MAX_HISTORY]
