# 02 — Features

## Desktop workstation

### Recording and review

- Live Emotiv Cortex acquisition with contact/battery telemetry.
- Hardware-free replay of bundled 14-channel EPOC recordings and deterministic
  synthetic input.
- Multichannel EEG traces, band-power bars, signal-quality and artifact flags.
- Event/phase markers and acquisition cadence/jitter/drift instrumentation.
- Export to JSON, NPZ, CSV, BIDS-like TSV, EDF, and review PNG.

### Experiments

- Versioned JSON experiment designs with phases, feedback flags, task types,
  conditions, and sham arms.
- go/no-go CPT, 2-back working memory, and visual oddball tasks.
- Pseudonymous participant registry and per-participant session grouping.
- Baseline-normalized closed-loop feedback with adaptive thresholds and artifact
  gating.

### Visualization

- Sensor-informed 3D scalp topography rendered in real time.
- Scrolling frontal/posterior time-frequency spectrograms.
- Session trend and post-session phase-shaded statistical review.
- Light and dark themes shared by QML and Python-rendered figures.

### Insights

- Attention, flow, cognitive load, and relaxation indices are computed from
  documented relative band-power heuristics.
- Export includes Studio-style attention, engagement, interest, excitement,
  stress, and relaxation summaries, plus method and confidence metadata.
- These are transparent research heuristics, not proprietary or clinical
  performance metrics.

## Open integration surface

- **JSON API** — loopback localhost endpoints for status, metrics, events,
  markers, and queued session control.
- **OSC** — metric and mental-command output for creative coding, music,
  visuals, and custom BCI applications.
- **LSL** — input boundary plus optional EEG and metric outlets for lab
  synchronization.
- **Portable cloud** — content-hashed local archive with optional replication
  through user-controlled sync backends.

## Landing site

- Static-export Next.js site describing platform capabilities, architecture,
  privacy posture, validation limits, and source links.
- Markdown blog pipeline and monochrome light/dark themes.

## Non-goals and guardrails

- No opaque cloud inference or account requirement.
- No medical/diagnostic claims.
- No representation of scalp topography as inverse source localization.
- No description of prerecorded replay as contingent neurofeedback.
