"""Export format validation tests."""

import csv
import json

import numpy as np
import pytest

from emotive_eeg_desktop.core.export import (
    write_channels_tsv,
    write_dataset_description,
    write_edf,
    write_events_tsv,
    write_metrics_csv,
)
from emotive_eeg_desktop.core.stream import CHANNELS


def test_metrics_csv_roundtrip(tmp_path):
    rows = [
        {"time": 0.0, "phase": "baseline", "attention": 50.0},
        {"time": 0.5, "phase": "baseline", "attention": 52.0},
    ]
    path = write_metrics_csv(tmp_path / "metrics.csv", rows)
    with path.open() as handle:
        parsed = list(csv.DictReader(handle))
    assert len(parsed) == 2
    assert parsed[0]["phase"] == "baseline"


def test_events_tsv_is_bids_like(tmp_path):
    events = [
        {"time": 1.0, "type": "phase_started", "title": "Baseline", "phase": "baseline"},
        {"time": 2.0, "type": "response", "outcome": "hit", "phase": "feedback_1"},
    ]
    path = write_events_tsv(tmp_path / "events.tsv", events)
    lines = path.read_text().strip().split("\n")
    assert lines[0] == "onset\tduration\ttrial_type\tvalue\tphase"
    assert "phase_started" in lines[1]
    assert "\thit\t" in lines[2]


def test_channels_tsv(tmp_path):
    path = write_channels_tsv(tmp_path / "channels.tsv")
    lines = path.read_text().strip().split("\n")
    assert len(lines) == len(CHANNELS) + 1
    assert "AF3\tEEG\tuV" in lines[1]


def test_edf_header_and_size(tmp_path):
    rng = np.random.default_rng(0)
    eeg = rng.normal(0, 20, (128 * 3, 14))  # 3 seconds
    path = write_edf(tmp_path / "raw.edf", eeg, 128)
    data = path.read_bytes()
    header_bytes = 256 + 256 * 14
    assert data[:8].strip() == b"0"
    assert int(data[184:192].decode().strip()) == header_bytes
    assert int(data[236:244].decode().strip()) == 3  # n records
    expected = header_bytes + 3 * 14 * 128 * 2
    assert len(data) == expected


def test_edf_roundtrip_scaling(tmp_path):
    eeg = np.zeros((128, 14), dtype=float)
    eeg[:, 0] = 100.0  # constant 100 uV on channel 0
    path = write_edf(tmp_path / "raw.edf", eeg, 128)
    data = path.read_bytes()
    header = 256 + 256 * 14
    first = int.from_bytes(data[header : header + 2], "little", signed=True)
    scale = (32767 - (-32768)) / (8191.0 - (-8192.0))
    physical = (first - (-32768)) / scale + (-8192.0)
    assert abs(physical - 100.0) < 0.15  # EDF 16-bit quantization is 0.25 uV


def test_edf_rejects_short_or_empty(tmp_path):
    with pytest.raises(ValueError):
        write_edf(tmp_path / "x.edf", np.empty((0, 14)), 128)
    with pytest.raises(ValueError):
        write_edf(tmp_path / "x.edf", np.zeros((64, 14)), 128)


def test_dataset_description(tmp_path):
    path = write_dataset_description(tmp_path / "dataset_description.json")
    payload = json.loads(path.read_text())
    assert payload["BIDSVersion"]
