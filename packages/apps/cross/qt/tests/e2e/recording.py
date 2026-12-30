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

# Canonical flow ordering — videos are numbered in this order so the directory
# reads as a walkthrough of the application rather than an alphabetical list.
# Unknown test names sort after these, alphabetically.
VIDEO_ORDER = [
    "test_qml_scene_loads_without_errors",
    "test_start_stop_restart_flow",
    "test_full_experiment_completes_and_reviews",
    "test_brain_and_spectrogram_images_update",
    "test_cpt_responses_register_as_events",
    "test_sham_phase_replays_reward_trajectory",
    "test_export_produces_all_artifacts",
    "test_participant_registration_end_to_end",
    "test_load_experiment_from_disk",
    "test_cortex_connect_without_credentials_fails_cleanly",
    "test_light_dark_roundtrip_live",
    "test_mode_persists_within_app_session",
    "test_every_qml_file_parses",
]


def video_filename(test_name: str) -> str:
    try:
        index = VIDEO_ORDER.index(test_name)
    except ValueError:
        index = len(VIDEO_ORDER) + sorted(n for n in [test_name] if n not in VIDEO_ORDER).index(
            test_name
        )
    return f"{index + 1:02d}-{test_name}.mp4"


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
        out = VIDEOS_DIR / video_filename(self.name)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                "8",
                "-i",
                str(self._tmpdir / "frame_%04d.png"),
                "-vf",
                "scale=1280:-2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "23",
                str(out),
            ],
            check=True,
            capture_output=True,
        )
        self.cleanup()
        return out

    def cleanup(self) -> None:
        shutil.rmtree(self._tmpdir, ignore_errors=True)
