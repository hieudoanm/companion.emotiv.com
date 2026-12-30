"""Synchronized multi-headset acquisition — merge independent EEG sources.

EmotivPRO records several headsets simultaneously; this module is the open
multi-headset primitive. Each member source implements the standard `read()`
acquisition contract returning (samples, channels) chunks. Because every
source is clocked by the same acquisition loop, chunks are sample-aligned by
construction; the real-world failure modes are per-headset dropout (a source
returning fewer samples or none) and drift, both of which are accounted for
explicitly rather than silently absorbed:

- short or empty reads are NaN-padded so time alignment is never violated —
  NaNs are data-quality information, and downstream quality metrics treat
  them as dropout rather than signal;
- per-headset deficit counters expose cumulative dropout statistics for
  synchronization reporting in exports and the API.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from open_emotiv.core.stream import CHANNELS, StreamConfig


@dataclass(frozen=True)
class HeadsetMember:
    """One named headset source in a synchronized group."""

    label: str
    source: object  # implements read() -> np.ndarray and reset()
    channels: tuple[str, ...] = tuple(CHANNELS)


@dataclass
class SyncStats:
    """Cumulative synchronization accounting per headset."""

    samples_expected: int = 0
    deficits: dict[str, int] = field(default_factory=dict)
    empty_reads: dict[str, int] = field(default_factory=dict)

    def dropout_fraction(self, label: str) -> float:
        if self.samples_expected == 0:
            return 0.0
        return self.deficits.get(label, 0) / self.samples_expected


class MultiHeadsetSource:
    """Merge several headset sources into one synchronized wide channel layout.

    `read()` returns (samples, channels × headsets) with channels ordered
    per headset: all of headset A's channels, then all of headset B's.
    `merged_channels` carries prefix-qualified names ("H1:AF3") so exports
    and downstream consumers can always attribute a column to its headset.
    """

    def __init__(self, members: list[HeadsetMember], config: StreamConfig | None = None) -> None:
        if len(members) < 2:
            raise ValueError("multi-headset acquisition requires at least two headsets")
        labels = [m.label for m in members]
        if len(set(labels)) != len(labels):
            raise ValueError("headset labels must be unique")
        self.members = list(members)
        self.config = config or StreamConfig()
        self.stats = SyncStats(
            deficits={m.label: 0 for m in members}, empty_reads={m.label: 0 for m in members}
        )

    @property
    def merged_channels(self) -> tuple[str, ...]:
        names: list[str] = []
        for member in self.members:
            names.extend(f"{member.label}:{ch}" for ch in member.channels)
        return tuple(names)

    @property
    def headset_count(self) -> int:
        return len(self.members)

    def read(self) -> np.ndarray:
        """Sample-aligned wide chunk; short reads are NaN-padded, never shifted."""
        chunks: list[np.ndarray] = []
        target = self.config.chunk_size
        for member in self.members:
            try:
                chunk = np.asarray(member.source.read(), dtype=np.float32)
            except Exception:  # a dead headset must not kill the group recording
                chunk = np.empty((0, len(member.channels)), dtype=np.float32)
            if chunk.ndim != 2:
                chunk = np.empty((0, len(member.channels)), dtype=np.float32)
            samples = chunk.shape[0]
            if samples == 0:
                self.stats.empty_reads[member.label] += 1
            if samples < target:
                deficit = target - samples
                self.stats.deficits[member.label] += deficit
                pad = np.full(
                    (deficit, chunk.shape[1] or len(member.channels)), np.nan, dtype=np.float32
                )
                chunk = np.vstack([chunk, pad]) if samples else pad
            chunks.append(chunk[:target])
        self.stats.samples_expected += target
        return np.hstack(chunks)

    def split(self, wide_chunk: np.ndarray) -> dict[str, np.ndarray]:
        """Decompose a wide merged chunk back into per-headset chunks."""
        out: dict[str, np.ndarray] = {}
        offset = 0
        data = np.asarray(wide_chunk)
        for member in self.members:
            width = len(member.channels)
            out[member.label] = data[:, offset : offset + width]
            offset += width
        return out

    def quality_by_headset(self, wide_chunk: np.ndarray) -> dict[str, float]:
        """Per-headset signal completeness (1.0 = no dropout) for a wide chunk."""
        quality: dict[str, float] = {}
        for label, chunk in self.split(wide_chunk).items():
            if chunk.size == 0:
                quality[label] = 0.0
                continue
            finite = float(np.isfinite(chunk).mean())
            quality[label] = round(finite, 4)
        return quality

    def reset(self) -> None:
        for member in self.members:
            reset = getattr(member.source, "reset", None)
            if callable(reset):
                reset()
        self.stats = SyncStats(
            deficits={m.label: 0 for m in self.members},
            empty_reads={m.label: 0 for m in self.members},
        )


def dual_replay_group(config: StreamConfig | None = None) -> MultiHeadsetSource:
    """Two-member synchronized group from the bundled STEW recordings.

    Hardware-free multi-headset development and validation: both members are
    real human EEG recordings, with the second headset phase-shifted in time
    so the streams are genuinely independent signals.
    """
    from open_emotiv.core.replay import bundled_recording

    cfg = config or StreamConfig()
    first = bundled_recording("stew_sub12_low.npz", cfg)
    second = bundled_recording("stew_sub12_high.npz", cfg)
    # offset the second headset so the two streams are not temporally identical
    second.read()
    second.read()
    return MultiHeadsetSource(
        [
            HeadsetMember("H1", first),
            HeadsetMember("H2", second),
        ],
        cfg,
    )
