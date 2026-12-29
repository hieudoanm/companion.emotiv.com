# emotive.eeg

Real-time EEG neurofeedback and visualization for attention and flow regulation
— built as an Emotiv NeuroDiscovery Grant prototype.

## Packages

- `packages/apps/cross/qt` — PySide6/QML desktop application: live Emotiv Cortex
  hardware client, real EPOC validation recordings, closed-loop artifact-gated
  neurofeedback, sham-controlled experiment designs, CPT/n-back/oddball tasks,
  participant registry, statistical session review, and BIDS-like/EDF exports.
- `packages/landing` — one-page Next.js project proposal and demo landing site.

## Desktop

```bash
cd packages/apps/cross/qt
uv sync --group dev
uv run pytest
uv run python scripts/run_benchmarks.py
uv run emotive-eeg-desktop
```

The desktop prototype now replays real 14-channel Emotiv EPOC recordings from
the CC-BY STEW workload dataset and runs a structured baseline → feedback → rest
→ transfer experiment. This validates the software path end to end, but
prerecorded replay is not contingent feedback. The acquisition layer is isolated
in `core/stream.py`/`core/replay.py` so an Emotiv Cortex or Lab Streaming Layer
source can replace replay without changing the UI or metric pipeline.

## Landing

```bash
cd packages/landing
pnpm install
pnpm dev
pnpm build
```
