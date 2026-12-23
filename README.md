# emotive.eeg

Real-time EEG neurofeedback and visualization for attention and flow regulation — built as an Emotiv NeuroDiscovery Grant prototype.

## Packages

- `packages/apps/desktop/qt` — PySide6/QML desktop application with a simulated real-time EEG stream, attention/flow metrics, signal visualization, and Python-rendered brain/scalp activation maps.
- `packages/landing` — one-page Next.js project proposal and demo landing site.

## Desktop

```bash
cd packages/apps/desktop/qt
uv sync --group dev
uv run pytest
uv run emotive-eeg-desktop
```

The desktop prototype currently streams synthetic 14-channel EEG. The acquisition layer is isolated in `core/stream.py` so an Emotiv Cortex or Lab Streaming Layer source can replace the simulator without changing the UI or metric pipeline.

## Landing

```bash
cd packages/landing
pnpm install
pnpm dev
pnpm build
```
