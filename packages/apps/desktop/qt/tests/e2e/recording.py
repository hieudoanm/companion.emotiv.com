"""Video recording harness for end-to-end tests.

Captures one frame per pump iteration while a test drives the application,
then encodes the sequence to mp4 with ffmpeg. Frames are written to a
temporary directory incrementally so memory use stays flat regardless of
test length.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

VIDEOS_DIR = Path(__file__).parents[2] / "videos"


class TestRecorder:
    def __init__(self, name: str) -> None:
        self.name = name
        self._tmpdir = Path(tempfile.mkdtemp(prefix="e2e-frames-"))
        self._count = 0
        self.enabled = shutil.which("ffmpeg") is not None

    def capture(self, root) -> None:
        if not self.enabled:
            return
        image = root.grabWindow()
        if image.isNull():
            return
        image.save(str(self._tmpdir / f"frame_{self._count:04d}.png"))
        self._count += 1

    @property
    def frames(self) -> int:
        return self._count

    def finalize(self) -> Path | None:
        if not self.enabled or self._count == 0:
            self.cleanup()
            return None
        VIDEOS_DIR.mkdir(exist_ok=True)
        out = VIDEOS_DIR / f"{self.name}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", "8",
                "-i", str(self._tmpdir / "frame_%04d.png"),
                "-vf", "scale=1280:-2",
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-crf", "23",
                str(out),
            ],
            check=True,
            capture_output=True,
        )
        self.cleanup()
        return out

    def cleanup(self) -> None:
        shutil.rmtree(self._tmpdir, ignore_errors=True)
