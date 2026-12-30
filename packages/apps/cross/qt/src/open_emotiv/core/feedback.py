"""Closed-loop neurofeedback controller.

Converts raw metric indices into a contingent reward signal using
individual baseline normalisation, exponential smoothing, adaptive
thresholding, and artifact gating. Supports sham replay for controlled
experiments.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import StrEnum

import numpy as np


class FeedbackTarget(StrEnum):
    ENGAGEMENT = "engagement"  # beta / (alpha + theta), frontal
    ATTENTION = "attention"  # composite attention index
    ALPHA_RELAXATION = "alpha_relaxation"  # alpha dominance
    FLOW = "flow"  # flow composite


@dataclass
class FeedbackConfig:
    target: FeedbackTarget = FeedbackTarget.ATTENTION
    smoothing: float = 0.25  # EMA weight of the newest sample (0-1)
    adaptive_rate: float = 0.02  # how fast the threshold tracks performance
    initial_threshold: float = 0.5  # normalised units
    freeze_on_artifact: bool = True
    min_reward: float = 0.0
    max_reward: float = 1.0


@dataclass
class FeedbackState:
    reward: float = 0.0
    raw_value: float = 0.0
    normalised: float = 0.0
    threshold: float = 0.5
    above_threshold: bool = False
    gated: bool = False  # true while artifacts suppress feedback
    active: bool = True


class FeedbackController:
    """Stateful closed-loop controller driven by per-window metric values."""

    def __init__(self, config: FeedbackConfig | None = None) -> None:
        self.config = config or FeedbackConfig()
        self.baseline_mean = 0.0
        self.baseline_std = 1.0
        self.state = FeedbackState()
        self._smoothed: float | None = None
        self._threshold = self.config.initial_threshold
        self._baseline_samples: list[float] = []
        self.baseline_ready = False
        self._sham_trajectory: deque[float] | None = None

    # -- baseline ------------------------------------------------------------

    def push_baseline_sample(self, value: float) -> None:
        self._baseline_samples.append(float(value))

    def finish_baseline(self) -> dict[str, float]:
        if len(self._baseline_samples) < 2:
            return {}
        self.baseline_mean = float(np.mean(self._baseline_samples))
        self.baseline_std = max(float(np.std(self._baseline_samples)), 1e-6)
        self.baseline_ready = True
        # Threshold starts one quarter std above the baseline mean performance.
        self._threshold = 0.5
        return {"mean": round(self.baseline_mean, 4), "std": round(self.baseline_std, 4)}

    # -- sham support ----------------------------------------------------------

    def load_sham_trajectory(self, values: list[float]) -> None:
        """Preload a recorded reward trajectory used instead of contingent feedback."""
        self._sham_trajectory = deque(float(np.clip(v, 0, 1)) for v in values)

    @property
    def sham_active(self) -> bool:
        return self._sham_trajectory is not None

    def clear_sham(self) -> None:
        self._sham_trajectory = None

    # -- closed loop -----------------------------------------------------------

    def update(
        self,
        metric_value: float,
        artifact: bool = False,
        feedback_enabled: bool = True,
    ) -> FeedbackState:
        """Advance the controller one step and return the visible feedback state."""
        if self.sham_active and self._sham_trajectory:
            reward = self._sham_trajectory.popleft()
            self.state = FeedbackState(
                reward=float(np.clip(reward, 0, 1)),
                raw_value=float(metric_value),
                threshold=self._threshold,
                gated=False,
                active=feedback_enabled,
            )
            return self.state

        self.state.raw_value = float(metric_value)
        if not feedback_enabled:
            self.state.active = False
            return self.state
        self.state.active = True

        if artifact and self.config.freeze_on_artifact:
            # Freeze feedback during artifacts: hold the last reward, mark gated.
            self.state.gated = True
            return self.state
        self.state.gated = False

        normalised = 0.0
        if self.baseline_ready:
            z = (metric_value - self.baseline_mean) / self.baseline_std
            normalised = float(1.0 / (1.0 + np.exp(-1.4 * z)))
        else:
            normalised = float(np.clip(metric_value / 100.0, 0, 1))

        if self._smoothed is None:
            self._smoothed = normalised
        else:
            alpha = self.config.smoothing
            self._smoothed = alpha * normalised + (1 - alpha) * self._smoothed

        above = self._smoothed >= self._threshold
        # Reward rises smoothly while above threshold and decays below it.
        step = 0.09 if above else -0.05
        reward = float(
            np.clip(self.state.reward + step, self.config.min_reward, self.config.max_reward)
        )

        # Adaptive threshold tracks recent performance so feedback stays challenging.
        direction = 1.0 if above else -1.0
        self._threshold = float(
            np.clip(self._threshold + direction * self.config.adaptive_rate * 0.1, 0.2, 0.9)
        )

        self.state = FeedbackState(
            reward=round(reward, 4),
            raw_value=float(metric_value),
            normalised=round(float(self._smoothed), 4),
            threshold=round(self._threshold, 4),
            above_threshold=above,
            gated=False,
            active=True,
        )
        return self.state

    def reset(self) -> None:
        config = self.config
        self.__init__(config)


def metric_for_target(snapshot, target: FeedbackTarget) -> float:
    """Extract the driving metric for a feedback target from a MetricsSnapshot."""
    if target == FeedbackTarget.ATTENTION:
        return snapshot.attention
    if target == FeedbackTarget.ENGAGEMENT:
        alpha = snapshot.band_power.get("alpha", 0.0)
        theta = snapshot.band_power.get("theta", 0.0)
        beta = snapshot.band_power.get("beta", 0.0)
        return 100.0 * (beta + 0.01) / (alpha + theta + 0.02)
    if target == FeedbackTarget.ALPHA_RELAXATION:
        return snapshot.relaxation
    if target == FeedbackTarget.FLOW:
        return snapshot.flow
    return snapshot.attention
