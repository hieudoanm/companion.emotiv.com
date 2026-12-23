# 04 — Architecture

## Repository layout

```text
emotive.eeg/
├── packages/
│   ├── apps/desktop/qt/     # PySide6 + QML desktop app (uv project)
│   │   ├── src/emotive_eeg_desktop/
│   │   │   ├── core/        # stream.py, metrics.py, viz.py — pure Python
│   │   │   ├── controllers/ # session.py (QObject bridge), theme.py
│   │   │   ├── qml/         # Main.qml + components/*
│   │   │   ├── app.py       # QQmlApplicationEngine + BrainImageProvider
│   │   │   └── __main__.py  # `emotive-eeg-desktop` entry point
│   │   └── tests/           # pytest, offscreen Qt
│   └── landing/             # Next.js 16 static export → GitHub Pages
├── assets/                  # branding SVG→PNG pipeline
├── docs/                    # this series
└── scripts/                 # install.sh, install-local.sh
```

## Layering (desktop)

```text
QML views ──► SessionController (QObject) ──► core.metrics ──► RingBuffer ──► StreamSource
   ▲                    │                          ▲
   └── BrainImageProvider│                          │
        ◄── core.viz (Matplotlib PNG)               │
```

- **`core/stream.py`** owns acquisition only: `StreamConfig`,
  `RingBuffer`, `SyntheticEEG`, `LSLStream`. Every source exposes
  `read() -> np.ndarray` shaped `(chunk, channels)`.
- **`core/metrics.py`** owns science only: `band_power_matrix` (FFT +
  relative power) and `compute_metrics` (the four indices). Pure NumPy,
  no Qt, no I/O.
- **`core/viz.py`** owns rasterization only: scalp/cortical Matplotlib
  figures → PNG bytes.
- **`controllers/session.py`** owns glue: a `QObject` that owns the
  stream + buffer, ticks on a timer, calls metrics, and exposes
  `Q_PROPERTY`-style accessors (`attention`, `flow`, `bandPower`,
  `channelSeries`, histories) to QML. It also throttles brain renders.
- **`app.py`** wires the engine and `BrainImageProvider`; **`__main__.py`**
  is a thin entry point.

## Key invariants

- The GUI thread never blocks: `read()` is non-blocking (`pull_chunk
timeout=0`), metrics run on bounded windows, viz renders are throttled.
- `RingBuffer` stores channel-major `(channels, capacity)` float32; the
  metrics window is always a fixed sample count, so indices are comparable
  across sessions.
- Channel names (`CHANNELS`, `FRONTAL`, `OCCIPITAL`) are the single source
  of truth shared by stream, metrics, and viz.

## Landing architecture

Next.js App Router, `output: "export"`, Tailwind v4 + daisyUI themes
(`emotive-eeg-dark` default). Blog posts are build-time Markdown → HTML
via `marked` in `src/lib/posts.ts`; pages are prerendered at build time.
No client-side data fetching — the site is fully static.
