# 02 — Features

## Desktop app (`packages/apps/desktop/qt`)

### Live signal view

- 8 stacked channel traces scrolling in real time (QML `EegCanvas`), fed by
  `SessionController.channelSeries`.
- 14-electrode EPOC-X montage ordering preserved end to end
  (`AF3 … AF4`).

### Neurofeedback indices

Four 0–100 scores computed every window by `core.metrics.compute_metrics`:

| Index          | Meaning                              | Dominant inputs                                                |
| -------------- | ------------------------------------ | -------------------------------------------------------------- |
| Attention      | Engaged processing vs. idling        | frontal beta/(alpha+theta) ratio, sigmoid-scaled               |
| Flow           | Deep-effortless-engagement composite | relaxed-focus term + occipital/frontal alpha modulation + beta |
| Cognitive load | Mental effort / overload             | frontal theta share + gamma                                    |
| Relaxation     | Alpha dominance                      | alpha/(alpha+beta+0.35·theta)                                  |

Each `MetricCard` shows the current value; `LineChart`s show attention and
flow history over the session.

### Band breakdown

`BandBars` shows relative power per band (delta→gamma) as proportions of the
window spectrum — always sums to ~1, making comparisons across sessions
meaningful.

### Cortical activation map

`core.viz.render_brain_png` rasterizes a scalp/cortical activation view
from per-channel engagement power via Matplotlib; `BrainImageProvider`
serves the PNG into QML. Regenerated on a throttled cadence, never per
frame.

### Session control

Start (demo stream), stop, reset; elapsed timer; status line surfaces
stream errors instead of freezing on stale data.

## Landing (`packages/landing`)

- Single-page proposal site: hero, live demo visual (canvas-simulated EEG),
  features, method, roadmap, proposal summary, CTA.
- `/blog` index + `/blog/[slug]` posts rendered from
  `packages/landing/blog/*.md` (optional frontmatter, reading time).
- Monochrome daisyUI themes (`emotive-eeg-dark` default,
  `emotive-eeg-light`), fully rounded controls, flat depth.

## Acquisition backends

| Backend        | Status                   | Notes                                                             |
| -------------- | ------------------------ | ----------------------------------------------------------------- |
| `SyntheticEEG` | default                  | Deterministic seeded signal with plausible band structure         |
| `LSLStream`    | optional (`pylsl` extra) | First resolved `type=EEG` LSL stream; Cortex exposes LSL natively |
| Cortex SDK     | planned                  | Direct `cortex` package integration post-grant                    |

## Edge interactions

- App launched with a file path / headless CI: `QT_QPA_PLATFORM=offscreen`
  keeps tests headless (set in `tests/conftest.py`).
- LSL requested but `pylsl` missing → `RuntimeError` with install hint,
  surfaced as app status — never a crash.
- Blog file under 50 words → skipped by the index (placeholder guard).
