# OpenEmotiv Desktop (Qt)

PySide6 + QtQuick/QML open EEG workstation for recording, experiments,
visualization, local insights, and API/OSC/LSL interoperability.

## Commands

```bash
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run python scripts/run_benchmarks.py
uv run open-emotiv
QT_QPA_PLATFORM=offscreen uv run python scripts/screenshot.py
```

## Architecture

- `core/stream.py` — acquisition boundary, synthetic test stream, optional LSL
  stream, ring buffer.
- `core/cortex.py` — live Emotiv hardware: Cortex API v2 JSON-RPC client with
  injectable transport (hardware-free tests use scripted fake transports).
- `core/replay.py` — bundled real STEW/Emotiv EPOC recording replay behind the
  same acquisition contract.
- `core/experiment.py` — versioned JSON experiment designs
  (phases/feedback/tasks/sham); example protocols in `experiments/`.
- `core/feedback.py` — closed-loop controller: baseline normalisation, EMA
  smoothing, adaptive threshold, artifact gating, sham replay.
- `core/artifacts.py` — artifact detection
  (amplitude/blink/EMG/dropout/flatline) and per-channel quality.
- `core/task.py` + `core/tasks.py` — go/no-go CPT, 2-back, visual oddball;
  `create_task(kind)` factory.
- `core/study.py` — pseudonymous participant registry and session store (local
  JSON).
- `core/longitudinal.py` — cross-session learning analysis: per-session
  comparable points, linear trends with honest meaningfulness gates (enough
  sessions, slope scale, r-squared), cohort aggregation, longitudinal figure.
- `core/stats.py` — per-phase statistics, Cohen's d, correlations, learning
  slope.
- `core/stimuli.py` — time-locked media stimulus sequences (text/image/blank),
  fixed/random/counterbalanced ordering, looping, gap intervals; events share
  the acquisition clock.
- `core/response.py` — per-stimulus metric response profiles (pre/post delta,
  peak, time-to-peak) aggregated per label and variant.
- `core/compare.py` — A/B variant and cross-session comparison with Cohen's d
  effect sizes, plus grouped-bar PNG rendering.
- `core/builder.py` — pure-function visual experiment-builder operations over
  immutable specs (add/remove/move/update phases) plus authoring hints.
- `core/indices.py` — literature-derived EEG indices with citations (engagement
  Pope 1995, workload Gevins 2003, fatigue Jap 2009, frontal alpha asymmetry
  Davidson 1998, arousal); raw ratios export alongside scaled values.
- `core/review.py` — post-session review computation and matplotlib review
  rendering.
- `core/export.py` — CSV metrics, BIDS-like events/channels TSV, minimal EDF
  writer.
- `core/epochs.py` — epoching/segmentation and ERP analysis: zero-phase
  band-pass prefilter, baseline correction, consumer-noise-aware rejection
  (widespread-or-severe rule), canonical N100/P200/N200/P300 measurement.
- `core/annotations.py` — post-session annotation store (sidecar JSON) with
  segment pairing; annotations join events for epoching and export.
- `core/pipeline.py` + `core/report.py` — local batch processing over session
  exports and self-contained HTML reports; `open-emotiv-report` CLI.
- Cortex motion (IMU) capture: the client subscribes to the `mot` stream; rows
  export as `-motion.csv` alongside EEG.
- `core/preprocessing.py` — causal band-pass filtering, artifact clipping,
  quality estimation.
- `core/benchmarks.py` — reproducible validation benchmarks.
- `core/metrics.py` — spectral band power and explainable
  attention/flow/load/relaxation indices.
- `core/spectral.py` — frequency-domain analysis: Welch PSDs, individual alpha
  peak frequency, power-weighted band coherence (frequencies weighted by shared
  power so narrowband synchronization is not diluted); PSD explorer and
  coherence-matrix rendering.
- `core/viz.py` — Python/matplotlib sensor-informed 3D scalp visualization
  (interactive rotation + per-band decomposition; per-channel band power lives
  in `core/metrics.py` `channel_band_power`).
- `core/api.py` — loopback JSON API; commands are queued onto the GUI thread.
- `core/mobile.py` — zero-install companion PWA shell (page, manifest, service
  worker); the hub serves a mirrored copy — drift is test-guarded.
- `core/hub.py` + `core/hubrelay.py` — self-hosted team server client and the
  best-effort background live-relay worker; relayed commands reuse the same
  queue as the LAN API, so the GUI thread stays the only writer.
- `core/mobile.py` — PRO Mobile companion: zero-install mobile/tablet web viewer
  (self-contained HTML/JS) served by the API over the LAN; pairing URLs carry
  the bearer token in the fragment (`#token=`) so it never reaches the server,
  and every data endpoint stays token-guarded.
- `core/osc.py` — dependency-free OSC UDP metric/command output.
- `core/lsl_outlet.py` — optional LSL EEG/metric outlets (`pylsl` extra).
- `core/cloud.py` — content-hashed local archive and user-controlled sync.
- `core/multistream.py` — synchronized multi-headset acquisition: sample-aligned
  merging, NaN-dropout accounting, per-headset decomposition and quality.
- `core/hub.py` — client for the self-hosted team server in `packages/server`.

- `core/insights.py` — transparent local session insight heuristics.
- `controllers/session.py` — real-time session state exposed to QML.
- `qml/` — Linear-inspired QtQuick interface (Live/Analysis/Settings pages);
  scientific logic must not move into QML.

## Conventions

- Keep acquisition, metrics, rendering, and UI separate.
- Real hardware support implements the `read()` acquisition contract without
  changing QML. Do not describe prerecorded replay as contingent neurofeedback.
- Sham feedback must never be visually distinguishable to participants; sham
  state is recorded only in export events.
- Do not present the illustrative scalp/cortical projection as source
  localization.
