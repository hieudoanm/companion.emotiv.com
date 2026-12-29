"""Download and reconstruct CC-BY STEW Emotiv EPOC recordings.

The MONSTER mirror stores 2-second windows with a 0.5-second stride. This
script uses HTTP range requests, verifies overlapping samples, reconstructs
continuous recordings, and writes compact NPZ files bundled with the app.
"""

from __future__ import annotations

import argparse
import csv
import json
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "emotive_eeg_desktop" / "data"
BASE = "https://huggingface.co/datasets/monster-monash/STEW/resolve/main"
NPY_URL = f"{BASE}/STEW_X.npy"
HEADER_BYTES = 128
WINDOW_SAMPLES = 256
STRIDE = 64
CHANNELS = 14
DTYPE_BYTES = 4
WINDOW_BYTES = WINDOW_SAMPLES * CHANNELS * DTYPE_BYTES
CHANNEL_NAMES = [
    "AF3",
    "F7",
    "F3",
    "FC5",
    "T7",
    "P7",
    "O1",
    "O2",
    "P8",
    "T8",
    "FC6",
    "F4",
    "F8",
    "AF4",
]


def download_text(name: str) -> str:
    return urllib.request.urlopen(f"{BASE}/{name}", timeout=30).read().decode("utf-8")


def contiguous_runs(values: list[int]) -> list[tuple[int, int, int]]:
    runs = []
    start = 0
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != values[start]:
            runs.append((values[start], start, i - start))
            start = i
    return runs


def fetch_windows(start: int, count: int) -> np.ndarray:
    first = HEADER_BYTES + start * WINDOW_BYTES
    last = HEADER_BYTES + (start + count) * WINDOW_BYTES - 1
    request = urllib.request.Request(NPY_URL, headers={"Range": f"bytes={first}-{last}"})
    payload = urllib.request.urlopen(request, timeout=120).read()
    expected = count * WINDOW_BYTES
    if len(payload) != expected:
        raise RuntimeError(f"Range request returned {len(payload)} bytes, expected {expected}")
    return np.frombuffer(payload, dtype="<f4").reshape(count, CHANNELS, WINDOW_SAMPLES).copy()


def reconstruct(windows: np.ndarray) -> tuple[np.ndarray, float]:
    count, channels, length = windows.shape
    total = (count - 1) * STRIDE + length
    signal = np.zeros((channels, total), dtype=np.float64)
    weights = np.zeros_like(signal)
    overlap_error = 0.0
    for index in range(count):
        part = slice(index * STRIDE, index * STRIDE + length)
        signal[:, part] += windows[index]
        weights[:, part] += 1.0
        if index:
            previous = windows[index - 1][:, STRIDE:]
            current = windows[index][:, :-STRIDE]
            overlap_error = max(overlap_error, float(np.max(np.abs(previous - current))))
    return (signal / weights).astype(np.float32), overlap_error


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", type=int, default=12)
    args = parser.parse_args()

    labels = [int(row[0]) for row in csv.reader(download_text("STEW_y.csv").splitlines())]
    subjects = [
        int(row[0]) for row in csv.reader(download_text("STEW_subject_id.csv").splitlines())
    ]
    # Each original recording is a 297-window subject run. Adjacent recordings
    # can share the same binary label, so recording boundaries come from the
    # subject runs rather than from label runs.
    blocks = {}
    for subject, start, count in contiguous_runs(subjects):
        if subject == args.subject:
            label = labels[start]
            if any(labels[i] != label for i in range(start, start + count)):
                raise RuntimeError("Inconsistent labels inside a recording block")
            blocks[label] = (start, count)
    if set(blocks) != {0, 1}:
        raise RuntimeError(f"Subject {args.subject} does not have low/high workload blocks")

    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"subject": args.subject, "license": "CC BY 4.0", "recordings": {}}
    for label, name in [(0, "low"), (1, "high")]:
        start, count = blocks[label]
        windows = fetch_windows(start, count)
        data, overlap_error = reconstruct(windows)
        if overlap_error != 0.0:
            raise RuntimeError(f"Overlap mismatch in {name} recording: {overlap_error}")
        output = OUT / f"stew_sub{args.subject:02d}_{name}.npz"
        np.savez_compressed(
            output,
            eeg=data.T.astype(np.float32),
            sampling_rate=np.array(128, dtype=np.int32),
            channels=np.array(CHANNEL_NAMES),
            subject=np.array(args.subject, dtype=np.int32),
            workload_label=np.array(name),
        )
        manifest["recordings"][name] = {
            "file": output.name,
            "samples": int(data.shape[1]),
            "seconds": round(data.shape[1] / 128, 2),
            "source_windows": [start, count],
        }
        print(f"wrote {output} ({output.stat().st_size / 1024:.1f} KiB)")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
