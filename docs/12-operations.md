# 12 — Operations

## Running the app

```bash
cd packages/apps/desktop/qt
uv sync --group dev
uv run emotive-eeg-desktop          # synthetic stream by default
uv run pytest                       # headless tests
```

Or after install: `emotive-eeg-desktop` from anywhere (uv tool venv is
self-contained).

## Acquisition backends

| Backend        | Setup                                                                                                           | Status surface                                                               |
| -------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `SyntheticEEG` | none — default                                                                                                  | status shows demo/synthetic mode                                             |
| `LSLStream`    | `pylsl` installed + an EEG app streaming `type=EEG` (e.g. Emotiv Cortex → LSL, or `labstreaminglayer` examples) | status shows connect/error; empty chunks are skipped, never plotted as zeros |
| Cortex SDK     | not yet implemented                                                                                             | —                                                                            |

`LSLStream.__init__` raises `RuntimeError` with an install hint when
`pylsl` is missing or no EEG stream resolves within 3 s — the controller
surfaces this as the status string rather than crashing.

## Session workflow

1. Launch → synthetic stream starts paused; press **Start** (demo).
2. Watch traces/indices; `attentionHistory`/`flowHistory` accumulate.
3. **Stop** freezes accumulation; **Reset** clears histories and buffer.
4. Brain map re-renders on a throttled cadence keyed by `brainVersion`.

## Troubleshooting

| Symptom                   | Likely cause                             | Fix                                                                                               |
| ------------------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------- |
| App won't start           | PySide6/Qt libs missing                  | `uv sync --group dev` (wheels included); on Linux install `libegl1`/`libgl1` if needed            |
| "pylsl is not installed"  | LSL backend selected without the extra   | install `pylsl` into the project env                                                              |
| "No LSL EEG stream found" | no compatible stream / wrong `type` prop | start Cortex/LSL source first; check `resolve_byprop("type","EEG")`                               |
| Flat-zero traces          | buffer still warming (< window samples)  | wait ~1 s; empty LSL chunks are skipped by design                                                 |
| Metrics look stuck        | GUI thread blocked by viz render         | brain renders are throttled; if persistent, profile `render_brain_png` cadence                    |
| Headless test failure     | missing offscreen platform               | `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen` — run via `uv run pytest`, not bare `pytest` |

## Logging / observability

No file logging yet — status is the `SessionController.status` string.
Session export (CSV/JSON of metric histories) is a planned milestone
(`docs/10-implementation-plan.md`).
