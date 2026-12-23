# 06 — API specification

## `core.stream`

```python
@dataclass(frozen=True)
class StreamConfig:
    sampling_rate: int = 128
    chunk_size: int = 16
    channels: tuple[str, ...] = CHANNELS

class RingBuffer:
    def __init__(self, capacity: int, channels: int) -> None: ...
    def append(self, chunk: np.ndarray) -> None: ...   # (samples, channels) → transpose
    def window(self, samples: int) -> np.ndarray: ...  # last N samples, (channels, N)

class SyntheticEEG:
    def __init__(self, config: StreamConfig | None = None, seed: int = 7) -> None: ...
    def read(self) -> np.ndarray: ...                  # (chunk_size, channels) float32

class LSLStream:
    def __init__(self, config: StreamConfig | None = None) -> None: ...  # raises RuntimeError if pylsl/stream missing
    def read(self) -> np.ndarray: ...                  # may return (0, channels) on timeout
```

Contract: sources return `(chunk_size, channels)` float32; an empty first
dimension means "no data this tick" — consumers must skip metrics for
empty chunks. New backends implement the same `read()` shape.

## `core.metrics`

```python
BANDS: dict[str, tuple[float, float]]  # delta…gamma

@dataclass(frozen=True)
class MetricsSnapshot:
    attention: float
    flow: float
    cognitive_load: float
    relaxation: float
    band_power: dict[str, float]
    channel_power: dict[str, float]

def band_power_matrix(window: np.ndarray, sampling_rate: int) -> dict[str, np.ndarray]: ...
def compute_metrics(window: np.ndarray, sampling_rate: int) -> MetricsSnapshot: ...
```

`window` is channel-major `(channels, samples)` from `RingBuffer.window`.
Windows shorter than 16 samples return zeroed band power — callers should
tick only once the buffer is warm.

## `core.viz`

```python
def render_brain_png(
    channel_power: dict[str, float], ...
) -> bytes: ...   # PNG bytes for BrainImageProvider
```

## `controllers.session.SessionController` (QObject → QML)

Properties: `running`, `status`, `attention`, `flow`, `cognitiveLoad`,
`relaxation`, `elapsed`, `bandPower` (list of `{name, value}`),
`channelSeries`, `attentionHistory`, `flowHistory`, `brainVersion`.

Slots: `startDemo()`, `stop()`, `reset()`.

Invoked from QML as context-property `session`; brain images load via
`image://brain/<version>` (`BrainImageProvider`).

## Executable

`emotive-eeg-desktop` (`__main__.py` → `app.run`) — no CLI flags today;
`QT_QPA_PLATFORM=offscreen` is the headless switch used by tests.
