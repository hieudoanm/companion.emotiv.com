# 12 — Operations

## Running the app

```bash
cd packages/apps/cross/qt
uv sync --group dev
uv run open-emotiv          # real-data replay by default
uv run pytest                       # headless tests
uv run python scripts/run_benchmarks.py  # validation report
```

Or after install: `open-emotiv` from anywhere (uv tool venv is self-contained).

## Acquisition backends

| Backend           | Setup                                                                                                                             | Status surface                                                                                        |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `ConditionReplay` | none — default; bundled STEW Emotiv EPOC low/high-workload recordings                                                             | status shows real-data replay mode                                                                    |
| `SyntheticEEG`    | none — retained for deterministic controlled tests                                                                                | synthetic test source only                                                                            |
| `LSLStream`       | `pylsl` installed + an EEG app streaming `type=EEG` (e.g. Emotiv Cortex → LSL, or `labstreaminglayer` examples)                   | status shows connect/error; empty chunks are skipped, never plotted as zeros                          |
| `CortexStream`    | EMOTIV Launcher running locally + `EMOTIV_CLIENT_ID`/`EMOTIV_CLIENT_SECRET` env vars; approve access in launcher on first connect | Settings page shows Cortex state machine (connecting/waiting_access/no_headset/ready/streaming/error) |

`LSLStream.__init__` raises `RuntimeError` with an install hint when `pylsl` is
missing or no EEG stream resolves within 3 s — the controller surfaces this as
the status string rather than crashing.

## Open integrations

- **JSON API** — enable from Settings or launch with `uv run open-emotiv --api`
  when running through uv (`open-emotiv --api` after installation). Endpoints
  are documented in `docs/06-api-specification.md`.
- **OSC** — enable from Settings, launch with `--osc`, or set
  `OPENEMOTIV_OSC=1`; default target is `127.0.0.1:57120`.
- **LSL outlets** — install with `uv sync --group dev --extra lsl`, then enable
  from Settings or launch with `--lsl-outlets`.
- **User-controlled cloud** — after **Export**, press **Publish** on the
  Analysis page. Artifacts are copied into `~/Documents/open-emotiv/cloud` with
  SHA-256 metadata; replicate that folder only through a backend you control.

## Session workflow

1. (Optional) open **Settings** — pick a participant, load an experiment JSON,
   or connect live hardware. Defaults: anonymous participant, built-in protocol,
   STEW replay.
2. Press **Start experiment**. Baseline runs first (120 s in the default
   protocol), collecting the samples used to normalise the feedback controller.
3. During feedback blocks the reward bar is the contingent signal; it freezes
   while the artifact detector flags the window (blink/EMG/amplitude/dropout).
4. During task phases, press **Space** (or click the stimulus card) on targets;
   hits, misses, false alarms, and reaction times are exported with EEG events.
   Metric cards are masked in no-feedback phases.
5. **Stop** pauses accumulation; **Reset** clears histories, events, and
   buffers.
6. At completion the **Analysis** page shows the statistical review: per-phase
   means, Δ vs baseline, Cohen's d, task performance, and insights.
7. **Export** writes JSON metadata + statistics, compressed NPZ raw EEG, metrics
   CSV, BIDS-like events/channels TSV, EDF, and a review PNG — grouped per
   participant when one is active.

## Sham-controlled designs

Experiment JSON phases can set `"sham": true` (requires `"feedback": true`). The
sham block replays the participant's own earlier contingent reward trajectory —
the display is identical but non-contingent. Sham state is recorded in export
events, never shown on screen. See `experiments/sham-controlled-pilot.json`.

## Troubleshooting

| Symptom                   | Likely cause                             | Fix                                                                                               |
| ------------------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------- |
| App won't start           | PySide6/Qt libs missing                  | `uv sync --group dev` (wheels included); on Linux install `libegl1`/`libgl1` if needed            |
| "pylsl is not installed"  | LSL backend selected without the extra   | install with `uv sync --group dev --extra lsl`                                                    |
| "No LSL EEG stream found" | no compatible stream / wrong `type` prop | start Cortex/LSL source first; check `resolve_byprop("type","EEG")`                               |
| Flat-zero traces          | buffer still warming (< window samples)  | wait ~1 s; empty LSL chunks are skipped by design                                                 |
| Metrics look stuck        | GUI thread blocked by viz render         | brain renders are throttled; if persistent, profile `render_brain_png` cadence                    |
| Headless test failure     | missing offscreen platform               | `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen` — run via `uv run pytest`, not bare `pytest` |

## Logging / observability

Runtime status is the `SessionController.status` string. Exported experiments
contain phase events, baseline statistics, metric rows, channel metadata, and a
compressed raw-EEG array. Validation benchmarks are written to `benchmarks/`.
