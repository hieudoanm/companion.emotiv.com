"""Application entry point and image provider coverage."""

from PySide6.QtCore import QTimer

from emotive_eeg_desktop.app import BrainImageProvider, build_engine, run


def test_brain_image_provider_dispatch(qapp):
    provider = BrainImageProvider()
    default = provider.requestImage("live", None, None)
    assert not default.isNull()
    review = provider.requestImage("review-latest", None, None)
    assert not review.isNull()
    # Invalid PNG data is ignored without crashing.
    provider.update_png(b"not-a-png")
    provider.update_review_png(b"also-not-png")
    # Valid 1x1 PNG updates the images.
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage

    image = QImage(4, 4, QImage.Format.Format_RGB32)
    image.fill("#FF0000")
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.ReadWrite)
    image.save(buffer, "PNG")
    png_bytes = bytes(buffer.data())
    provider.update_png(png_bytes)
    assert provider.requestImage("live", None, None).width() == 4
    provider.update_review_png(png_bytes)
    assert provider.requestImage("review1", None, None).width() == 4


def test_build_engine_context_properties(qapp):
    engine, controllers = build_engine()
    ctx = engine.rootContext()
    assert ctx.contextProperty("session") is controllers["session"]
    assert ctx.contextProperty("theme") is controllers["theme"]
    import shiboken6

    shiboken6.delete(engine)


def test_run_executes_and_quits(qapp):
    # Schedule an immediate quit so run() returns instead of blocking forever.
    app = qapp
    engine_holder = {}
    original_build = build_engine

    def build_and_schedule():
        engine, controllers = original_build()
        engine_holder["engine"] = engine
        QTimer.singleShot(50, app.quit)
        return engine, controllers

    import emotive_eeg_desktop.app as app_module

    original = app_module.build_engine
    app_module.build_engine = build_and_schedule
    try:
        code = run([])
    finally:
        app_module.build_engine = original
    assert code == 0


def test_main_entrypoint(monkeypatch):
    monkeypatch.setattr("emotive_eeg_desktop.app.run", lambda argv=None: 0)
    from emotive_eeg_desktop.__main__ import main

    assert main() == 0
