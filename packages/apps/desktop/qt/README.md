# Emotive EEG Desktop

A modern PySide6/QtQuick desktop prototype for real-time EEG neurofeedback and visualization for attention and flow regulation.

## Features

- Real 14-channel Emotiv EPOC validation recordings at 128 Hz from the CC-BY STEW workload dataset
- Five-minute timed experiment protocol: two-minute baseline, two feedback blocks, rest, and no-feedback transfer with masked metric feedback
- Stateful causal 1–45 Hz band-pass filtering and simple artifact containment
- Real-time attention, flow, cognitive-load, and relaxation estimates
- Deterministic go/no-go continuous-performance task with hit, miss, false-alarm, and reaction-time events
- Baseline calibration, phase transitions, event markers, raw-data recording, and JSON/NPZ export
- Multi-channel EEG trace canvas, band-power view, session trend, and signal-quality indicator
- Python-rendered cortical/scalp activation visualization
- Dark Linear-inspired interface built in QML

## Run

```bash
uv sync --group dev
uv run emotive-eeg-desktop
```

The application defaults to real-data replay. Prerecorded data are not contingent neurofeedback; they validate the end-to-end software path until live Emotiv hardware is connected.

## Validate

```bash
uv run pytest
uv run ruff check .
uv run python scripts/run_benchmarks.py
```

Benchmark outputs are written to `benchmarks/benchmark-results.json` and `benchmarks/benchmark-results.md`.

## Validation data

Bundled recordings are adapted extracts from the STEW: Simultaneous Task EEG Workload Dataset, recorded with a 14-channel Emotiv EPOC at 128 Hz. See `src/emotive_eeg_desktop/data/README.md` for citation, license, and reconstruction details.

Regenerate them with:

```bash
uv run python scripts/prepare_stew_data.py --subject 12
```

## Real hardware path

`core/stream.py` defines the acquisition boundary. `core/replay.py` implements that contract using real recordings; the next step is an Emotiv Cortex or Lab Streaming Layer implementation with the same `read()` interface. EmotivPRO can stream through LSL, while the Cortex API supports direct programmatic access.
