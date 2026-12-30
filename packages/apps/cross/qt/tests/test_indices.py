"""Literature-index contracts and validation."""

from __future__ import annotations

import numpy as np
import pytest

from open_emotiv.core.indices import (
    INDEX_COMPUTERS,
    compute_indices,
    engagement_index,
    frontal_alpha_asymmetry,
    index_rows,
)
from open_emotiv.core.stream import CHANNELS

FS = 128


def make_power(alpha_scale=0.3, beta_scale=0.3, theta_scale=0.3, f3_alpha=None, f4_alpha=None):
    """Uniform band-power matrix with optional FAA manipulation."""
    n = len(CHANNELS)
    alpha = np.full((n, 1), alpha_scale)
    beta = np.full((n, 1), beta_scale)
    theta = np.full((n, 1), theta_scale)
    if f3_alpha is not None:
        alpha[CHANNELS.index("F3")] = f3_alpha
    if f4_alpha is not None:
        alpha[CHANNELS.index("F4")] = f4_alpha
    return {
        "delta": np.full((n, 1), 0.1),
        "theta": theta,
        "alpha": alpha,
        "beta": beta,
        "gamma": np.full((n, 1), 0.1),
    }


def test_engagement_rises_with_beta_dominance():
    low = engagement_index(make_power(beta_scale=0.1, alpha_scale=0.4, theta_scale=0.3))
    high = engagement_index(make_power(beta_scale=0.5, alpha_scale=0.15, theta_scale=0.1))
    assert high.value > low.value
    assert high.raw > low.raw
    # Method and citation travel with the reading.
    assert "beta" in high.method
    assert "Pope" in high.citation


def test_engagement_monotonic_in_beta():
    values = [
        engagement_index(make_power(beta_scale=b, alpha_scale=0.3, theta_scale=0.3)).raw
        for b in (0.1, 0.2, 0.4, 0.8)
    ]
    assert values == sorted(values)


def test_faa_sign_matches_davidson():
    # Stronger right alpha (F4) means more LEFT activity → positive FAA.
    right_alpha = frontal_alpha_asymmetry(make_power(f3_alpha=0.3, f4_alpha=0.6))
    left_alpha = frontal_alpha_asymmetry(make_power(f3_alpha=0.6, f4_alpha=0.3))
    assert right_alpha.raw > 0
    assert left_alpha.raw < 0
    assert right_alpha.value > 50 > left_alpha.value
    # Symmetric alpha centers near 50.
    symmetric = frontal_alpha_asymmetry(make_power())
    assert symmetric.raw == pytest.approx(0.0, abs=0.01)
    assert symmetric.value == pytest.approx(50.0, abs=2.0)


def test_workload_and_fatigue_direction():
    from open_emotiv.core.indices import fatigue_index, workload_index

    # High frontal theta + low parietal alpha = high workload.
    power = make_power(alpha_scale=0.15, theta_scale=0.5)
    high_load = workload_index(power)
    low_load = workload_index(make_power(alpha_scale=0.45, theta_scale=0.1))
    assert high_load.raw > low_load.raw
    assert high_load.value > low_load.value
    # Slow-wave dominance = fatigue.
    tired = fatigue_index(make_power(alpha_scale=0.5, theta_scale=0.35, beta_scale=0.05))
    alert = fatigue_index(make_power(alpha_scale=0.1, theta_scale=0.1, beta_scale=0.5))
    assert tired.value > alert.value


def test_all_indices_have_provenance():
    indices = compute_indices(make_power())
    assert set(indices) == set(INDEX_COMPUTERS)
    for reading in indices.values():
        assert reading.citation, "every index must carry its literature source"
        assert reading.method
        assert 0.0 <= reading.value <= 100.0
        assert np.isfinite(reading.raw)


def test_index_rows_export_shape():
    rows = index_rows(compute_indices(make_power()))
    assert len(rows) == len(INDEX_COMPUTERS)
    assert all({"index", "value", "raw", "method", "citation"} <= set(row) for row in rows)
