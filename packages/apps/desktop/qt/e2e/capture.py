"""End-to-end capture: drive the app through its pages in both themes.

Renders offscreen (QT_QPA_PLATFORM=offscreen) and grabs each window state into
``e2e/screenshots/<theme>/NN-name.png``. All data is synthetic — the app's
test stream generates the EEG signal; no hardware or real recordings involved.

Run from ``packages/apps/desktop/qt``:

    uv run python e2e/capture.py
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

QT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QT_DIR / "src"))

from PySide6.QtGui import QGuiApplication  # noqa: E402

from emotive_eeg_desktop.app import build_engine  # noqa: E402

ROOT = QT_DIR / "e2e" / "screenshots"


def pump(app: QGuiApplication, seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


def run_theme(app: QGuiApplication, theme: str) -> list[Path]:
    engine, controllers = build_engine()
    if not engine.rootObjects():
        raise RuntimeError("QML engine produced no root object")
    controllers["theme"].setMode(theme)
    session = controllers["session"]
    root = engine.rootObjects()[0]
    out_dir = ROOT / theme
    out_dir.mkdir(parents=True, exist_ok=True)
    captured: list[Path] = []

    def snap(name: str) -> None:
        app.processEvents()
        path = out_dir / name
        root.grabWindow().save(str(path))
        captured.append(path)
        print(path)

    pump(app, 0.4)
    snap("01-ready.png")

    session.startExperiment()
    pump(app, 1.5)
    snap("02-live-early.png")

    pump(app, 6.0)
    snap("03-live-established.png")

    session.stop()
    pump(app, 0.4)
    snap("04-paused.png")

    session.startExperiment()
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
    from emotive_eeg_desktop.core.experiment import ExperimentPhase, ExperimentSpec

    session.reset()
    session.spec = ExperimentSpec(
        name="e2e",
        phases=(
            ExperimentPhase("baseline", "Baseline", "", 6.0),
            ExperimentPhase("feedback_1", "Feedback", "", 6.0, "high", True, "cpt"),
        ),
    )
    for _ in range(30):
        session._tick()
    session._stream_time = 6.0
    for _ in range(60):
        session._tick()
    root.setProperty("currentPage", 1)
    pump(app, 0.8)
    snap("08-analysis-page.png")

    root.setProperty("currentPage", 2)
    pump(app, 0.5)
    snap("09-settings-page.png")

    return captured


def main() -> int:
    import os
    import subprocess

    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["light", "dark"], default=None)
    args = parser.parse_args()

    # Each theme gets its own process: a second QQmlApplicationEngine in the
    # same QGuiApplication is unreliable.
    if args.theme is None:
        rc = 0
        for theme in ("light", "dark"):
            proc = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "--theme", theme],
                check=False,
            )
            rc = rc or proc.returncode
        return rc

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication(sys.argv)

    try:
        shots = run_theme(app, args.theme)
    except Exception as exc:  # noqa: BLE001 - surface as non-zero exit
        print(f"{args.theme}: FAILED {exc}")
        return 1
    print(f"{args.theme}: {len(shots)} screenshots -> {ROOT / args.theme}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
