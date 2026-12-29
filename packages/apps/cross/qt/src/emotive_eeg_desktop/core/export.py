"""Offline analysis exports: CSV metrics, BIDS-like TSV events, EDF raw EEG."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from emotive_eeg_desktop.core.stream import CHANNELS

PHYSICAL_MIN_UV = -8192.0
PHYSICAL_MAX_UV = 8191.0
DIGITAL_MIN = -32768
DIGITAL_MAX = 32767


def write_metrics_csv(path: str | Path, metric_rows: list[dict]) -> Path:
    path = Path(path)
    if not metric_rows:
        path.write_text("")
        return path
    fields = list(metric_rows[0].keys())
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(metric_rows)
    return path


BIDS_COLUMNS = ["onset", "duration", "trial_type", "value", "phase"]


def _event_to_bids(event: dict) -> dict:
    kind = str(event.get("type", "unknown"))
    value = event.get("outcome") or event.get("symbol") or event.get("title") or ""
    return {
        "onset": event.get("time", event.get("task_time", 0.0)),
        "duration": 0.0,
        "trial_type": kind,
        "value": value,
        "phase": event.get("phase", ""),
    }


def write_events_tsv(path: str | Path, events: list[dict]) -> Path:
    """BIDS-like events file compatible with analysis toolchains."""
    path = Path(path)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=BIDS_COLUMNS, delimiter="\t", extrasaction="ignore"
        )
        writer.writeheader()
        for event in events:
            writer.writerow(_event_to_bids(event))
    return path


def write_channels_tsv(path: str | Path, channels: list[str] | None = None) -> Path:
    path = Path(path)
    channels = channels or CHANNELS
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["name", "type", "units", "sampling_frequency"])
        for name in channels:
            writer.writerow([name, "EEG", "uV", 128])
    return path


def write_edf(
    path: str | Path, eeg: np.ndarray, sampling_rate: int, channels: list[str] | None = None
) -> Path:
    """Minimal EDF writer — 16-bit integer records, one record per second."""
    path = Path(path)
    data = np.asarray(eeg, dtype=np.float64)  # sample-major (samples, channels)
    if data.ndim != 2 or data.shape[0] == 0:
        raise ValueError("EDF export requires a non-empty (samples, channels) array")
    channels = channels or CHANNELS
    n_signals = data.shape[1]
    samples_per_record = sampling_rate
    n_records = data.shape[0] // samples_per_record
    if n_records == 0:
        raise ValueError("Need at least one second of EEG for EDF export")

    header_bytes = 256 + 256 * n_signals

    def field(text: str, width: int) -> bytes:
        return text.ljust(width)[:width].encode("ascii")

    out = bytearray()
    out += field("0", 8)
    out += field("emotive-eeg", 80)
    out += field("recording", 80)
    out += field("01.01.01", 8)
    out += field("00.00.00", 8)
    out += field(str(header_bytes), 8)
    out += field("", 44)
    out += field(str(n_records), 8)
    out += field("1", 8)
    out += field(str(n_signals), 4)
    for block in (
        [name.ljust(16)[:16] for name in channels[:n_signals]],
        ["".ljust(80) for _ in range(n_signals)],  # transducer type
        ["uV".ljust(8)[:8] for _ in range(n_signals)],
        [str(int(PHYSICAL_MIN_UV)).ljust(8) for _ in range(n_signals)],
        [str(int(PHYSICAL_MAX_UV)).ljust(8) for _ in range(n_signals)],
        [str(DIGITAL_MIN).ljust(8) for _ in range(n_signals)],
        [str(DIGITAL_MAX).ljust(8) for _ in range(n_signals)],
        ["bandpass 1-45Hz".ljust(80) for _ in range(n_signals)],
        [str(samples_per_record).ljust(8) for _ in range(n_signals)],
        ["".ljust(32) for _ in range(n_signals)],
    ):
        for entry in block:
            out += entry.encode("ascii")
    assert len(out) == header_bytes

    scale = (DIGITAL_MAX - DIGITAL_MIN) / (PHYSICAL_MAX_UV - PHYSICAL_MIN_UV)
    body = bytearray()
    for record in range(n_records):
        start = record * samples_per_record
        stop = start + samples_per_record
        for channel in range(n_signals):
            physical = np.clip(data[start:stop, channel], PHYSICAL_MIN_UV, PHYSICAL_MAX_UV)
            digital = np.round((physical - PHYSICAL_MIN_UV) * scale + DIGITAL_MIN).astype("<i2")
            body += digital.tobytes()
    path.write_bytes(bytes(out + body))
    return path


def write_dataset_description(path: str | Path, name="emotive-eeg session") -> Path:
    path = Path(path)
    payload = {"Name": name, "BIDSVersion": "1.8.0", "DatasetType": "raw"}
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path
