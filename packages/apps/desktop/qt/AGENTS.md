# Emotive EEG Desktop (Qt)

PySide6 + QtQuick/QML desktop prototype for real-time EEG neurofeedback.

## Commands

```bash
uv sync --group dev
uv run pytest
uv run ruff check .
uv run emotive-eeg-desktop
QT_QPA_PLATFORM=offscreen uv run python scripts/screenshot.py
```

## Architecture

- `core/stream.py` — acquisition boundary, synthetic stream, optional LSL stream, ring buffer.
- `core/metrics.py` — spectral band power and explainable attention/flow/load/relaxation indices.
- `core/viz.py` — Python/matplotlib scalp and stylized cortical visualization.
- `controllers/session.py` — real-time session state exposed to QML.
- `qml/` — Linear-inspired QtQuick interface; scientific logic must not move into QML.

## Conventions

- Keep acquisition, metrics, rendering, and UI separate.
- Real hardware support should implement the `read()` acquisition contract in `core/stream.py` without changing QML.
- Do not present the illustrative scalp/cortical projection as source localization.
