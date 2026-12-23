# 05 — Data model

## Montage

14 channels in EPOC-X order (`core.stream.CHANNELS`):

```text
AF3 F7 F3 FC5 T7 P7 O1 O2 P8 T8 FC6 F4 F8 AF4
```

Region sets used by metrics:

- `FRONTAL` = {AF3, AF4, F3, F4, F7, F8, FC5, FC6}
- `OCCIPITAL` = {O1, O2, P7, P8}

## Stream buffers

| Type               | Shape                                                     | Notes                                                      |
| ------------------ | --------------------------------------------------------- | ---------------------------------------------------------- |
| `StreamConfig`     | `sampling_rate=128`, `chunk_size=16`, `channels=CHANNELS` | frozen dataclass                                           |
| `RingBuffer._data` | `(channels, capacity)` float32, channel-major             | append takes `(chunk, channels)`, transposes               |
| Stream chunk       | `(chunk_size, channels)` float32                          | `(0, channels)` on LSL timeout — callers must handle empty |

## Frequency bands

Relative band power over a window (FFT of the Hann-tapered, mean-centered
signal; each band's power divided by total 1 Hz+ power):

| Band  | Range (Hz) | Typical association         |
| ----- | ---------- | --------------------------- |
| delta | 1–4        | deep sleep, slow waves      |
| theta | 4–8        | drowsiness, memory, effort  |
| alpha | 8–13       | relaxed wakefulness, idling |
| beta  | 13–30      | active processing, focus    |
| gamma | 30–45      | binding, high load          |

## Metric indices (`MetricsSnapshot`)

Frozen dataclass, all values rounded to 1 decimal (0–100 scale):

| Field            | Formula (simplified)                                                              |
| ---------------- | --------------------------------------------------------------------------------- |
| `attention`      | sigmoid of frontal `beta/(alpha+theta)` engagement ratio                          |
| `flow`           | composite of relaxed-focus proximity, occipital↔frontal alpha modulation, beta    |
| `cognitive_load` | frontal theta share + gamma term                                                  |
| `relaxation`     | global alpha dominance ratio                                                      |
| `band_power`     | `{band: mean relative power across channels}`                                     |
| `channel_power`  | `{channel: (beta+0.01)/(alpha+theta+0.02)}` per channel — drives the cortical map |

## Session state (`SessionController`)

- `running`, `status` (string surfaced in UI), `elapsed` seconds.
- Histories: `attentionHistory`, `flowHistory` (bounded deque per
  session, rendered by `LineChart`).
- `brainVersion` int — increments each time a new brain PNG is pushed, so
  QML reloads the image only on change.
- No persistence yet: sessions are in-memory only (see
  `docs/10-implementation-plan.md` for the export milestone).
