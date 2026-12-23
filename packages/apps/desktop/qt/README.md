# Emotive EEG Desktop

A modern PySide6/QtQuick desktop prototype for real-time EEG neurofeedback and visualization for attention and flow regulation.

## Features

- Simulated 14-channel EEG stream at 128 Hz
- Real-time attention, flow, cognitive-load, and relaxation estimates
- Multi-channel EEG trace canvas
- Band-power visualization
- Attention/flow session trend
- Python-rendered cortical/scalp activation visualization
- Dark Linear-inspired interface built in QML

## Run

```bash
uv sync --group dev
uv run emotive-eeg-desktop
```

## Validate

```bash
uv run pytest
uv run ruff check .
```

## Real hardware path

The current acquisition source is synthetic so the interface and signal pipeline can be evaluated without hardware. `core/stream.py` defines the boundary where an Emotiv Cortex or Lab Streaming Layer implementation should be added. EmotivPRO can stream through LSL, while the Cortex API supports direct programmatic access.
