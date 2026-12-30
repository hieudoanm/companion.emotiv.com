"""Spectral analysis — PSDs, alpha peak recovery, coherence."""

import numpy as np

from open_emotiv.core.spectral import (
    compute_coherence,
    compute_psds,
    render_coherence_png,
    render_psd_png,
)
from open_emotiv.core.stream import CHANNELS

RATE = 128


def sine_mix(freqs_amps, n=1024, rate=RATE, seed=0):
    t = np.arange(n) / rate
    out = []
    rng = np.random.default_rng(seed)
    for ch_freqs in freqs_amps:
        sig = sum(amp * np.sin(2 * np.pi * f * t) for f, amp in ch_freqs)
        out.append(sig + rng.normal(scale=0.02, size=n))
    return np.asarray(out)


def test_psd_recovers_injected_peak():
    data = sine_mix([[(10.0, 1.0)] for _ in range(len(CHANNELS))])
    psd = compute_psds(data, RATE, CHANNELS)
    assert psd.psds.shape == (len(CHANNELS), len(psd.freqs))
    # the 10 Hz injection must dominate every channel's spectrum
    idx10 = int(np.argmin(np.abs(psd.freqs - 10.0)))
    idx30 = int(np.argmin(np.abs(psd.freqs - 30.0)))
    for ch in range(len(CHANNELS)):
        assert psd.psds[ch][idx10] > 100 * psd.psds[ch][idx30]


def test_alpha_peak_recovery():
    data = sine_mix([[(10.5, 1.0)] for _ in range(len(CHANNELS))])
    psd = compute_psds(data, RATE, CHANNELS)
    for ch in CHANNELS:
        assert abs(psd.alpha_peaks[ch] - 10.5) < 1.0
    assert abs(psd.alpha_peak_global - 10.5) < 1.0


def test_coherence_high_for_shared_rhythm():
    shared = sine_mix([[(10.0, 1.0)]], n=1024)[0]
    rng = np.random.default_rng(1)
    data = np.asarray([shared + rng.normal(scale=0.05, size=shared.size) for _ in CHANNELS])
    result = compute_coherence(data, RATE, CHANNELS, band="alpha")
    off_diag = result.matrix[~np.eye(len(CHANNELS), dtype=bool)]
    assert np.mean(off_diag) > 0.8


def test_coherence_low_for_independent_noise():
    rng = np.random.default_rng(2)
    data = rng.normal(size=(len(CHANNELS), 1024))
    result = compute_coherence(data, RATE, CHANNELS, band="alpha")
    off_diag = result.matrix[~np.eye(len(CHANNELS), dtype=bool)]
    assert np.mean(off_diag) < 0.4  # chance coherence stays well below driven coherence


def test_coherence_band_selection():
    data = sine_mix([[(20.0, 1.0)] for _ in range(len(CHANNELS))])
    beta_result = compute_coherence(data, RATE, CHANNELS, band="beta")
    assert beta_result.band == "beta"
    assert beta_result.band_range == (13.0, 30.0)
    alpha_result = compute_coherence(data, RATE, CHANNELS, band="alpha")
    beta_off = beta_result.matrix[~np.eye(len(CHANNELS), dtype=bool)]
    alpha_off = alpha_result.matrix[~np.eye(len(CHANNELS), dtype=bool)]
    assert np.mean(beta_off) > np.mean(alpha_off)


def test_render_psd_png_produces_image():
    data = sine_mix([[(10.0, 1.0)] for _ in range(len(CHANNELS))])
    psd = compute_psds(data, RATE, CHANNELS)
    png = render_psd_png(psd)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 10000


def test_render_coherence_png_produces_image():
    rng = np.random.default_rng(3)
    data = rng.normal(size=(len(CHANNELS), 1024))
    result = compute_coherence(data, RATE, CHANNELS)
    png = render_coherence_png(result)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 5000


def test_real_stew_replay_has_measurable_spectra():
    pytest.importorskip("open_emotiv.core.replay")
    from open_emotiv.core.replay import ConditionReplay

    replay = ConditionReplay()
    chunks = [replay.read() for _ in range(120)]
    # read() is sample-major (samples, channels) — stack samples then transpose
    data = np.concatenate(chunks, axis=0).T
    rate = 128  # STEW recordings are resampled to the standard 128 Hz stream rate
    psd = compute_psds(data, rate, CHANNELS)
    # real EEG: total power positive, alpha peak inside 7–14 Hz
    assert psd.psds.sum() > 0
    assert 7.0 <= psd.alpha_peak_global <= 14.0
    coh = compute_coherence(data, rate, CHANNELS)
    assert coh.matrix.shape == (len(CHANNELS), len(CHANNELS))
    assert np.all(coh.matrix >= 0) and np.all(coh.matrix <= 1)


import pytest  # noqa: E402 — kept at bottom for the importorskip pattern

# -- controller integration ---------------------------------------------------


def test_controller_computes_spectral_rows_on_completion(monkeypatch, tmp_path):
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController
    from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("open_emotiv.controllers.session.render_brain_png", lambda *_a, **_k: b"")
    ctl = SessionController(BrainImageProvider())
    ctl.spec = ExperimentSpec(
        name="tiny",
        phases=(ExperimentPhase("baseline", "Baseline", "", 4.0),),
    )
    ctl.startExperiment()
    for _ in range(40):
        ctl._tick()
    assert ctl.completed
    assert ctl.spectralReady
    channels = [row["channel"] for row in ctl.alphaPeakModel]
    assert "global" in channels
    assert len(channels) == len(CHANNELS) + 1
    global_row = next(r for r in ctl.alphaPeakModel if r["channel"] == "global")
    assert 4.0 <= global_row["alpha_peak_hz"] <= 14.0


def test_export_writes_spectral_artifacts(monkeypatch, tmp_path):
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController
    from open_emotiv.core.experiment import ExperimentPhase, ExperimentSpec

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("open_emotiv.controllers.session.render_brain_png", lambda *_a, **_k: b"")
    ctl = SessionController(BrainImageProvider())
    ctl.spec = ExperimentSpec(
        name="tiny",
        phases=(ExperimentPhase("baseline", "Baseline", "", 4.0),),
    )
    ctl.startExperiment()
    for _ in range(40):
        ctl._tick()
    ctl.exportSession()
    out = tmp_path / "Documents" / "open-emotiv"
    stems = {p.name.split("-metrics")[0].split("-events")[0] for p in out.iterdir()}
    assert any((out / f"{stem}-psd.csv").exists() for stem in stems), list(out.iterdir())
    assert any((out / f"{stem}-coherence.csv").exists() for stem in stems)
    assert any((out / f"{stem}-psd.png").exists() for stem in stems)
    assert any((out / f"{stem}-coherence.png").exists() for stem in stems)
    assert any((out / f"{stem}-alphapeaks.csv").exists() for stem in stems)
