# 12 — Operations

## Running the app

```bash
cd packages/apps/desktop/qt
uv sync --group dev
uv run emotive-eeg-desktop          # real-data replay by default
uv run pytest                       # headless tests
uv run python scripts/run_benchmarks.py  # validation report
```

Or after install: `emotive-eeg-desktop` from anywhere (uv tool venv is
self-contained).

## Acquisition backends

| Backend           | Setup                                                                                                           | Status surface                                                               |
| ----------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `ConditionReplay` | none — default; bundled STEW Emotiv EPOC low/high-workload recordings                                           | status shows real-data replay mode                                           |
| `SyntheticEEG`    | none — retained for deterministic controlled tests                                                              | synthetic test source only                                                   |
| `LSLStream`       | `pylsl` installed + an EEG app streaming `type=EEG` (e.g. Emotiv Cortex → LSL, or `labstreaminglayer` examples) | status shows connect/error; empty chunks are skipped, never plotted as zeros |
| Cortex SDK        | not yet implemented                                                                                             | —                                                                            |

`LSLStream.__init__` raises `RuntimeError` with an install hint when
`pylsl` is missing or no EEG stream resolves within 3 s — the controller
surfaces this as the status string rather than crashing.

## Session workflow

1. Launch → real-data experiment starts paused; press **Start experiment**.
2. Baseline runs for 120 s, followed by feedback I, rest, feedback II, and transfer
   (300 s total; each bundled low/high-workload recording is used exactly once).
3. During feedback and transfer blocks, press **Space** (or click the stimulus card)
   when the go/no-go letter is **X**; hits, misses, false alarms, and reaction times
   are exported with the EEG events. Metric cards are masked during transfer so
   the final block is a no-feedback measurement.
4. Phase events and metrics accumulate; raw EEG is retained for export.
5. **Stop** pauses accumulation; **Reset** clears histories, events, and buffers.
6. **Export** writes paired JSON metadata/metrics and compressed NPZ raw EEG.
7. Brain map re-renders on a throttled cadence keyed by `brainVersion`.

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

Runtime status is the `SessionController.status` string. Exported experiments
contain phase events, baseline statistics, metric rows, channel metadata, and a
compressed raw-EEG array. Validation benchmarks are written to `benchmarks/`.
