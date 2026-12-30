# Emotiv Companion Desktop

A PySide6/QtQuick open EEG workstation for recording, experiment execution,
local analysis, 3D visualization, and interoperability with Emotiv-compatible
hardware and open research tools.

## Features

### Acquisition

- **Live Emotiv hardware** through the Cortex API (`core/cortex.py`) — JSON-RPC
  over the local Cortex service with contact-quality and battery telemetry;
  credentials via `EMOTIV_CLIENT_ID`/`EMOTIV_CLIENT_SECRET`
- **Real-data replay** from bundled 14-channel Emotiv EPOC recordings at 128 Hz
  (CC-BY STEW workload dataset) for hardware-free validation
- Acquisition boundary (`read()` contract) shared by live, replayed, synthetic,
  and LSL sources

### Closed-loop neurofeedback

- Baseline-normalised feedback controller with exponential smoothing, adaptive
  thresholding, and artifact gating (`core/feedback.py`)
- Configurable feedback targets: attention, engagement (β/(α+θ)), alpha
  relaxation, flow
- **Sham feedback** — yoked replay of earlier contingent trajectories for
  single-blind controlled designs
- Artifact detection: high-amplitude excursions, frontal blinks, EMG/gamma
  contamination, electrode dropout and flatline (`core/artifacts.py`)

### Experiment system

- **Versioned JSON experiment designs** (`core/experiment.py`) — phases,
  feedback flags, tasks, sham conditions; examples in `experiments/`
- Three validated cognitive tasks: go/no-go CPT, 2-back working memory, visual
  oddball (`core/tasks.py`)
- **Participant registry** — pseudonymous local participant management with
  per-participant session grouping (`core/study.py`)
- Default 5-minute protocol: baseline, two feedback blocks, rest, no-feedback
  transfer with masked metrics

### Open platform integrations

- **Localhost JSON API** (`core/api.py`) — status, latest metrics, events,
  session control, and external markers; loopback by default with optional
  bearer-token protection for explicit non-loopback binds
- **BCI-OSC output** (`core/osc.py`) — dependency-free Open Sound Control UDP
  encoding for performance metrics and mental-command events
- **LSL outlets** (`core/lsl_outlet.py`) — optional EEG and metric streams for
  EEGLAB, MATLAB, PsychoPy, and synchronized lab hardware (`--extra lsl`)
- **User-controlled cloud** (`core/cloud.py`) — content-hashed portable session
  archive that can replicate through Syncthing, Dropbox, iCloud, or lab storage
- **Transparent local insights** (`core/insights.py`) — Studio-style attention,
  engagement, interest, excitement, stress, and relaxation heuristics with the
  method and confidence included in every export

### Analysis and interoperability

- Post-session review: phase-shaded trajectories, per-phase statistics, Cohen's
  d effect sizes, behavior–physiology correlations (`core/review.py`,
  `core/stats.py`)
- Export formats: JSON metadata, compressed NPZ raw EEG, metrics CSV, BIDS-like
  events/channels TSV, EDF, review PNG (`core/export.py`)
- Multi-channel EEG trace canvas, band-power view, session trend, artifact
  flags, and signal-quality indicators
- **Time-frequency spectrogram** — scrolling frontal/posterior STFT heatmaps
  over the trailing 30 s (`core/spectrogram.py`); alpha modulation, EMG
  contamination and dropouts are visible at a glance
- Python-rendered sensor-informed 3D scalp/topographic visualization
- **Acquisition timing instrumentation** — per-chunk cadence jitter and
  wall-clock/stream drift statistics embedded in every export
- Dark Linear-inspired interface built in QML with Live/Analysis/Settings pages
- **Light and dark themes** — full palette switching including the
  Python-rendered figures, toggle in the header or Settings, persisted across
  launches

## Run

```bash
uv sync --group dev
uv run open-emotiv
```

The application defaults to real-data replay. Prerecorded data are not
contingent neurofeedback; they validate the end-to-end software path until live
Emotiv hardware is connected.

## Validate

```bash
uv run pytest          # unit + integration + end-to-end (tests/e2e)
uv run ruff check .
uv run python scripts/run_benchmarks.py
```

End-to-end runs automatically record one mp4 per test into `videos/` —
frame-grabbed from the live offscreen application while each test drives it,
encoded with ffmpeg. Delete the directory contents freely; they regenerate on
every e2e run.

Benchmark outputs are written to `benchmarks/benchmark-results.json` and
`benchmarks/benchmark-results.md`.

## Validation data

Bundled recordings are adapted extracts from the STEW: Simultaneous Task EEG
Workload Dataset, recorded with a 14-channel Emotiv EPOC at 128 Hz. See
`src/open_emotiv/data/README.md` for citation, license, and reconstruction
details.

## Hardware validation

`experiments/eyes-open-closed-validation.json` implements the classic
Berger-effect check: occipital alpha power must rise clearly during the
eyes-closed phase. Run it against a live headset before first use — if the
pipeline cannot reproduce the oldest replicated finding in EEG, nothing
downstream is trustworthy. The automated benchmark suite additionally verifies
sensitivity to a synthetic 2x alpha amplitude increase.

## Installable bundles

```bash
make bundle   # PyInstaller -> dist/Emotiv Companion.app (macOS) or platform equivalent
```

The spec (`open-emotiv.spec`) bundles the QML scene, the bundled STEW replay
recordings, and the shipped experiment designs. Windows/Linux builds use the
same spec on their respective platforms — PyInstaller does not cross-compile.

Regenerate them with:

```bash
uv run python scripts/prepare_stew_data.py --subject 12
```

## Live Emotiv hardware

The Cortex client (`core/cortex.py`) implements the Emotiv Cortex API v2
handshake: `requestAccess` → `authorize` → `queryHeadsets` → `controlDevice` →
`createSession` → `subscribe` for `eeg` + `dev` streams. To use it:

1. Install and run EMOTIV Launcher, pair the headset.
2. Create a Cortex app at https://www.emotiv.com/developer/ and export:
   `EMOTIV_CLIENT_ID` and `EMOTIV_CLIENT_SECRET`.
3. Open the **Settings** page → **Live Emotiv hardware** and approve access in
   the launcher on first connect.

Live hardware makes feedback contingent on the participant's own EEG; replay
mode is explicitly non-contingent. `LSLStream` remains available for
EmotivPRO/LSL pipelines.

## Experiment designs

Ready-made protocols in `experiments/`:

- `attention-regulation-default.json` — the built-in 5-minute protocol
- `sham-controlled-pilot.json` — single-blind sham-controlled pilot
- `working-memory-nback.json` — engagement feedback during 2-back
- `oddball-attention.json` — visual oddball with alpha-relaxation feedback

Load them from the **Settings** page, or copy/edit the JSON to design new
protocols.
