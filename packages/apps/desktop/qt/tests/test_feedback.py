"""Closed-loop feedback controller tests."""

import numpy as np

from emotive_eeg_desktop.core.feedback import (
    FeedbackConfig,
    FeedbackController,
    FeedbackTarget,
    metric_for_target,
)
from emotive_eeg_desktop.core.metrics import MetricsSnapshot


def snapshot(**bands):
    power = {"delta": 0.2, "theta": 0.2, "alpha": 0.3, "beta": 0.2, "gamma": 0.1}
    power.update(bands)
    return MetricsSnapshot(50.0, 60.0, 40.0, 70.0, power, {})


def test_baseline_normalisation_and_reward_rise():
    ctl = FeedbackController(FeedbackConfig(smoothing=1.0, adaptive_rate=0.0))
    for value in [50.0, 52.0, 48.0, 51.0, 49.0]:
        ctl.push_baseline_sample(value)
    baseline = ctl.finish_baseline()
    assert baseline["mean"] == 50.0
    assert ctl.baseline_ready
    # High metric values should drive reward upward over successive updates.
    rewards = [ctl.update(90.0).reward for _ in range(6)]
    assert rewards[-1] > rewards[0] >= 0.0
    assert ctl.state.above_threshold


def test_artifact_gating_freezes_reward():
    ctl = FeedbackController()
    ctl.update(80.0)
    ctl.update(85.0)
    before = ctl.state.reward
    gated = ctl.update(10.0, artifact=True)
    assert gated.gated
    assert gated.reward == before
    resumed = ctl.update(10.0)
    assert not resumed.gated


def test_disabled_feedback_is_inactive():
    ctl = FeedbackController()
    state = ctl.update(70.0, feedback_enabled=False)
    assert not state.active


def test_sham_replays_prerecorded_trajectory():
    ctl = FeedbackController()
    ctl.load_sham_trajectory([0.2, 0.5, 0.8])
    assert ctl.sham_active
    assert ctl.update(0.0).reward == 0.2
    assert ctl.update(0.0).reward == 0.5
    assert ctl.update(0.0).reward == 0.8
    ctl.clear_sham()
    assert not ctl.sham_active


def test_adaptive_threshold_stays_bounded():
    ctl = FeedbackController(FeedbackConfig(smoothing=1.0))
    for _ in range(400):
        ctl.update(100.0)
    assert 0.2 <= ctl.state.threshold <= 0.9


def test_metric_for_target_engagement():
    snap = snapshot(alpha=0.2, theta=0.2, beta=0.3)
    value = metric_for_target(snap, FeedbackTarget.ENGAGEMENT)
    expected = 100.0 * (0.3 + 0.01) / (0.2 + 0.2 + 0.02)
    assert np.isclose(value, expected)
