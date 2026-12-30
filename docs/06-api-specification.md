# 06 — API specification

This document covers the internal Python interfaces and the external localhost
JSON/OSC/LSL interoperability surface.

## Acquisition boundary

Every acquisition source implements:

```python
def read() -> np.ndarray:
    """Return a sample-major chunk shaped (samples, channels), float32."""
```

Implementations:

| Source            | Module           | Notes                                                |
| ----------------- | ---------------- | ---------------------------------------------------- |
| `SyntheticEEG`    | `core/stream.py` | Deterministic development source                     |
| `LSLStream`       | `core/stream.py` | Optional input from first resolved `type=EEG` stream |
| `ConditionReplay` | `core/replay.py` | Bundled real STEW/EPOC validation recordings         |
| `CortexStream`    | `core/cortex.py` | Live Emotiv hardware through Cortex API v2           |

UI and metric code consume only this contract and must not depend on a specific
hardware SDK.

## Metrics API

`core.metrics.compute_metrics(window, sampling_rate)` returns a
`MetricsSnapshot` with:

- `attention`, `flow`, `cognitive_load`, `relaxation` — 0–100 explainable
  heuristic indices.
- `band_power` — relative delta/theta/alpha/beta/gamma power.
- `channel_power` — per-channel engagement-like ratios used for topography.

These are local heuristics, not vendor-validated performance metrics.

## Localhost JSON API

`core/api.py` implements `Emotiv CompanionApiServer`. The default bind is
`127.0.0.1:8765`; a bearer token is mandatory for non-loopback binds. Command
requests are queued and drained by the GUI thread.

### GET `/health`

Returns service liveness:

```json
{ "ok": true, "service": "companion.emotiv.com" }
```

### GET `/v1/status`

Returns running state, source, experiment, participant, elapsed time, phase, and
integration state.

### GET `/v1/metrics/latest`

Returns the latest metric snapshot, signal quality, artifact state, reward, and
band-power object.

### GET `/v1/events?limit=100`

Returns up to 1000 recent experiment, task, phase, and external marker events.

### POST `/v1/markers`

Queues an external event marker. Body example:

```json
{ "label": "stimulus-start", "stimulus": "video-a" }
```

### POST `/v1/session/start` and `/v1/session/stop`

Queues session control. Responses are `202 Accepted` because execution occurs on
the GUI thread.

## OSC surface

`core/osc.py` implements a dependency-free OSC 1.0 UDP encoder for float32,
int32, strings, booleans, and nil. Default target: `127.0.0.1:57120`.

Metric messages:

- `/openemotiv/metrics/attention`
- `/openemotiv/metrics/flow`
- `/openemotiv/metrics/cognitive-load`
- `/openemotiv/metrics/relaxation`
- `/openemotiv/metrics/signal-quality`
- `/openemotiv/metrics/reward`

Command events use `/openemotiv/mental-command` with a string command and float
intensity.

## LSL surface

`core/lsl_outlet.py` defines optional outlets when `--extra lsl`/`pylsl` is
installed:

- `Emotiv Companion EEG` — `type=EEG`, channel count matching the active
  montage, nominal sampling rate 128 Hz by default.
- `Emotiv Companion Metrics` — `type=Metrics`, irregular rate, channels
  `attention`, `flow`, `cognitive_load`, `relaxation`, `signal_quality`,
  `reward`.

The input `LSLStream` and output outlets are independent; either can be used
without the other.

## Export formats

`core/export.py` writes:

- compressed NPZ raw EEG arrays,
- metrics CSV,
- BIDS-like events/channels TSV,
- minimal EDF,
- JSON metadata/review,
- review PNG.

Session JSON also contains timing statistics, experiment design, task summary,
statistics, and transparent local insight output.

## Local cloud archive

`core/cloud.py` stores published exports under
`~/Documents/open-emotiv/cloud/sessions/<session-id>/`, records SHA-256 hashes
in `index.json`, and can replicate that folder into another user-controlled
location. It is synchronization infrastructure, not a hosted service.
