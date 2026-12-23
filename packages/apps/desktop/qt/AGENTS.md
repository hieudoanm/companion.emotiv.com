# Emotive EEG Desktop (Qt)

PySide6 + QtQuick/QML desktop prototype for real-time EEG neurofeedback.

## Commands

```bash
uv sync --group dev
uv run pytest
uv run ruff check .
uv run python scripts/run_benchmarks.py
uv run emotive-eeg-desktop
QT_QPA_PLATFORM=offscreen uv run python scripts/screenshot.py
```

## Architecture

- `core/stream.py` — acquisition boundary, synthetic test stream, optional LSL stream, ring buffer.
- `core/replay.py` — bundled real STEW/Emotiv EPOC recording replay behind the same acquisition contract.
- `core/experiment.py` — baseline/feedback/rest/transfer experiment phase machine.
- `core/task.py` — deterministic go/no-go continuous-performance task and response scoring.
- `core/preprocessing.py` — causal band-pass filtering, artifact clipping, quality estimation.
- `core/benchmarks.py` — reproducible validation benchmarks.
- `core/metrics.py` — spectral band power and explainable attention/flow/load/relaxation indices.
- `core/viz.py` — Python/matplotlib scalp and stylized cortical visualization.
- `controllers/session.py` — real-time session state exposed to QML.
- `qml/` — Linear-inspired QtQuick interface; scientific logic must not move into QML.

## Conventions

- Keep acquisition, metrics, rendering, and UI separate.
- Real hardware support should implement the `read()` acquisition contract in `core/stream.py` without changing QML. Do not describe prerecorded replay as contingent neurofeedback.
- Do not present the illustrative scalp/cortical projection as source localization.
