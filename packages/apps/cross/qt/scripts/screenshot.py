"""Capture an offscreen screenshot series of the desktop prototype."""

from __future__ import annotations

import sys
import time
from pathlib import Path

from PySide6.QtGui import QGuiApplication

from open_emotiv.app import build_engine

OUT_DIR = Path(__file__).parents[1] / "screenshots"


def pump(app: QGuiApplication, seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


def capture(root, name: str) -> Path:
    OUT_DIR.mkdir(exist_ok=True)
    out = OUT_DIR / name
    root.grabWindow().save(str(out))
    print(out)
    return out


def make_contact_sheet(paths: list[Path], dark: bool = True) -> Path:
    from PIL import Image, ImageDraw, ImageOps

    thumb_w = 720
    chrome = "#08090D" if dark else "#F4F5F8"
    foreground = "#A6ADBB" if dark else "#4B5261"
    thumbs = []
    for path in paths:
        image = Image.open(path).convert("RGB")
        ratio = thumb_w / image.width
        thumb = image.resize((thumb_w, round(image.height * ratio)))
        label = ImageOps.expand(thumb, border=(0, 0, 0, 34), fill=chrome)
        ImageDraw.Draw(label).text((12, thumb.height + 8), path.name, fill=foreground)
        thumbs.append(label)
    width = thumb_w * 2
    rows = (len(thumbs) + 1) // 2
    height = thumbs[0].height * rows
    sheet = Image.new("RGB", (width, height), chrome)
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((index % 2) * thumb_w, (index // 2) * thumb.height))
    out = OUT_DIR / "00-contact-sheet.png"
    sheet.save(out)
    print(out)
    return out


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["dark", "light"], default="dark")
    parser.add_argument(
        "--out", default=None, help="output directory (default screenshots/<theme>)"
    )
    args = parser.parse_args()

    global OUT_DIR
    OUT_DIR = Path(args.out) if args.out else Path(__file__).parents[1] / "screenshots" / args.theme

    app = QGuiApplication(sys.argv)
    engine, controllers = build_engine()
    if not engine.rootObjects():
        return 1
    theme = controllers["theme"]
    original_mode = theme.mode
    theme.setMode(args.theme)
    root = engine.rootObjects()[0]
    session = controllers["session"]
    captured: list[Path] = []

    def snap(name: str) -> None:
        app.processEvents()
        captured.append(capture(root, name))

    pump(app, 0.4)
    snap("01-ready.png")

    session.startExperiment()  # type: ignore[attr-defined]
    pump(app, 1.5)
    snap("02-live-early.png")

    pump(app, 6.0)
    snap("03-live-established.png")

    session.stop()  # type: ignore[attr-defined]
    pump(app, 0.4)
    snap("04-paused.png")

    session.startExperiment()  # type: ignore[attr-defined]
    pump(app, 2.0)
    snap("05-resumed.png")

    root.setWidth(1120)
    root.setHeight(760)
    pump(app, 0.6)
    snap("06-compact-window.png")

    root.setWidth(1440)
    root.setHeight(920)
    pump(app, 0.5)
    snap("07-full-window.png")

    # Analysis page — drive a short synthetic experiment to completion first.
    from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

    session.reset()  # type: ignore[attr-defined]
    session.spec = ExperimentSpec(
        name="screenshot",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 6.0),
            ExperimentPhase("feedback_1", "Feedback", "", 6.0, "high", True, "cpt"),
        ),
    )
    for _ in range(30):
        session._tick()  # type: ignore[attr-defined]
    session._stream_time = 6.0  # type: ignore[attr-defined]
    for _ in range(60):
        session._tick()  # type: ignore[attr-defined]
    root.setProperty("currentPage", 1)
    pump(app, 0.8)
    snap("08-analysis-page.png")

    root.setProperty("currentPage", 2)
    pump(app, 0.6)
    snap("09-builder-page.png")

    root.setProperty("currentPage", 3)
    pump(app, 0.5)
    snap("10-settings-page.png")

    make_contact_sheet(captured, dark=args.theme == "dark")

    theme.setMode(original_mode)  # restore the user's persisted preference

    import shiboken6

    shiboken6.delete(engine)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
