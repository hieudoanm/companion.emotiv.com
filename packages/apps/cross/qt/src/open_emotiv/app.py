"""Application entry point — QML shell over the EEG processing core."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQuickControls2 import QQuickStyle

from open_emotiv.controllers.session import SessionController
from open_emotiv.controllers.theme import Theme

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
        self._erp = QImage(980, 560, QImage.Format.Format_RGB32)
        self._erp.fill("#0B0D12")
        self._compare = QImage(980, 520, QImage.Format.Format_RGB32)
        self._compare.fill("#0B0D12")
        self._psd = QImage(980, 520, QImage.Format.Format_RGB32)
        self._psd.fill("#0B0D12")
        self._coherence = QImage(560, 500, QImage.Format.Format_RGB32)
        self._coherence.fill("#0B0D12")
        self._longitudinal = QImage(980, 520, QImage.Format.Format_RGB32)
        self._longitudinal.fill("#0B0D12")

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

    def update_erp_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._erp = image

    def update_compare_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._compare = image

    def update_psd_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._psd = image

    def update_coherence_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._coherence = image

    def update_longitudinal_png(self, data: bytes) -> None:
        image = QImage.fromData(data, "PNG")
        if not image.isNull():
            self._longitudinal = image

    def requestImage(self, image_id, size, requested_size):  # noqa: N802 - Qt API
        key = str(image_id)
        if key.startswith("review"):
            return self._review
        if key.startswith("spectrogram"):
            return self._spectrogram
        if key.startswith("erp"):
            return self._erp
        if key.startswith("compare"):
            return self._compare
        if key.startswith("psd"):
            return self._psd
        if key.startswith("coherence"):
            return self._coherence
        if key.startswith("longitudinal"):
            return self._longitudinal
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
    raw_argv = list(sys.argv if argv is None else argv)
    parser = argparse.ArgumentParser(prog="open-emotiv")
    parser.add_argument(
        "--api",
        nargs="?",
        const=8765,
        type=int,
        metavar="PORT",
        help="enable the loopback JSON API (default port 8765)",
    )
    parser.add_argument("--osc", action="store_true", help="enable OSC output to 127.0.0.1:57120")
    parser.add_argument(
        "--lsl-outlets", action="store_true", help="enable LSL EEG and metric outlets"
    )
    args, qt_args = parser.parse_known_args(raw_argv[1:])
    program = raw_argv[0] if raw_argv else "open-emotiv"

    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([program, *qt_args])
    app.setApplicationName("Emotiv Companion")
    app.setOrganizationName("Emotiv Companion")

    import signal

    signal.signal(signal.SIGINT, lambda _signum, _frame: app.quit())
    engine, controllers = build_engine()
    if not engine.rootObjects():
        return 1
    session = controllers["session"]
    if args.api is not None:
        session.start_api(port=args.api)
    if args.osc:
        session.configureOsc("127.0.0.1", 57120)
    if args.lsl_outlets:
        session.enableLSLOutlets()
    code = app.exec()
    import shiboken6

    shiboken6.delete(engine)
    app.processEvents()
    return code
