# emotive.eeg

Real-time EEG neurofeedback and visualization for attention and flow regulation — built as an Emotiv NeuroDiscovery Grant prototype.

## Packages

- `packages/apps/desktop/qt` — PySide6/QML desktop application with real Emotiv EPOC validation recordings, a timed neurofeedback experiment, attention/flow metrics, signal visualization, and Python-rendered brain/scalp activation maps.
- `packages/landing` — one-page Next.js project proposal and demo landing site.

## Desktop

```bash
cd packages/apps/desktop/qt
uv sync --group dev
uv run pytest
uv run python scripts/run_benchmarks.py
uv run emotive-eeg-desktop
```

The desktop prototype now replays real 14-channel Emotiv EPOC recordings from the CC-BY STEW workload dataset and runs a structured baseline → feedback → rest → transfer experiment. This validates the software path end to end, but prerecorded replay is not contingent feedback. The acquisition layer is isolated in `core/stream.py`/`core/replay.py` so an Emotiv Cortex or Lab Streaming Layer source can replace replay without changing the UI or metric pipeline.

## Landing

```bash
cd packages/landing
pnpm install
pnpm dev
pnpm build
```
