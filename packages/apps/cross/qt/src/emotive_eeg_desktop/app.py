"""Application entry point — QML shell over the EEG processing core."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQuickControls2 import QQuickStyle

from emotive_eeg_desktop.controllers.session import SessionController
from emotive_eeg_desktop.controllers.theme import Theme

QML_DIR = Path(__file__).parent / "qml"


class BrainImageProvider(QQuickImageProvider):
    """In-memory image bridge for Python-rendered brain visualizations."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._image = QImage(980, 500, QImage.Format.Format_RGB32)
        self._image.fill("#0B0D12")
        self._review = QImage(1060, 620, QImage.Format.Format_RGB32)
        self._review.fill("#0B0D12")
        self._spectrogram = QImage(980, 420, QImage.Format.Format_RGB32)
        self._spectrogram.fill("#0B0D12")

    def update_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._image = image

    def update_review_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._review = image

    def update_spectrogram_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._spectrogram = image

    def requestImage(self, image_id, size, requested_size):  # noqa: N802 - Qt API
        key = str(image_id)
        if key.startswith("review"):
            return self._review
        if key.startswith("spectrogram"):
            return self._spectrogram
        return self._image


def build_engine() -> tuple[QQmlApplicationEngine, dict[str, object]]:
    provider = BrainImageProvider()
    theme = Theme()
    session = SessionController(provider, theme=theme)
    theme.changed.connect(session.refreshVisuals)
    controllers = {
        "theme": theme,
        "session": session,
        "brainProvider": provider,
    }
    engine = QQmlApplicationEngine()
    for name, obj in controllers.items():
        if name != "brainProvider":
            engine.rootContext().setContextProperty(name, obj)
    engine.addImageProvider("brain", provider)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    return engine, controllers


def run(argv: list[str] | None = None) -> int:
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication(sys.argv if argv is None else argv)
    app.setApplicationName("Emotive EEG")
    app.setOrganizationName("Emotive EEG")

    import signal

    signal.signal(signal.SIGINT, lambda _signum, _frame: app.quit())
    engine, _controllers = build_engine()
    if not engine.rootObjects():
        return 1
    code = app.exec()
    import shiboken6

    shiboken6.delete(engine)
    app.processEvents()
    return code
