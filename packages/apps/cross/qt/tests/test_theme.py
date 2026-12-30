"""Theme palettes, switching, persistence, and figure theming."""

import numpy as np

from open_emotiv.controllers.theme import DARK, LIGHT, PALETTES, Theme
from open_emotiv.core.review import render_review_png
from open_emotiv.core.spectrogram import render_spectrogram_png
from open_emotiv.core.viz import render_brain_png


def test_palettes_have_matching_keys():
    assert set(DARK) == set(LIGHT)
    assert len(DARK) >= 24


def test_default_mode_is_dark(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    theme = Theme()
    assert theme.mode == "dark"
    assert theme.isDark
    assert theme.bg == DARK["bg"]


def test_tokens_exposed_as_properties(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    theme = Theme()
    for key in DARK:
        assert getattr(theme, key) == DARK[key]


def test_switch_to_light_updates_every_token(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    theme = Theme()
    theme.setMode("light")
    assert theme.mode == "light"
    assert not theme.isDark
    for key in LIGHT:
        assert getattr(theme, key) == LIGHT[key]


def test_toggle_roundtrip(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    theme = Theme()
    theme.toggle()
    assert theme.mode == "light"
    theme.toggle()
    assert theme.mode == "dark"


def test_invalid_mode_rejected(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    theme = Theme()
    theme.setMode("neon")
    assert theme.mode == "dark"


def test_mode_persists_across_instances(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    Theme().setMode("light")
    assert Theme().mode == "light"
    assert (tmp_path / "Documents" / "open-emotiv" / "settings.json").exists()


def test_corrupt_settings_fall_back_to_dark(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    path = tmp_path / "Documents" / "open-emotiv" / "settings.json"
    path.parent.mkdir(parents=True)
    path.write_text("not json")
    assert Theme().mode == "dark"


def test_changed_signal_fires(monkeypatch, tmp_path):
    from pathlib import Path

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    theme = Theme()
    fired = []
    theme.changed.connect(lambda: fired.append(1))
    theme.setMode("light")
    assert fired
    theme.setMode("light")  # no-op — no duplicate signal
    assert len(fired) == 1


def test_figures_render_both_palettes():
    rng = np.random.default_rng(0)
    samples = rng.normal(0, 5, (128 * 5, 14))
    rows = [
        {
            "time": i / 8,
            "phase": "baseline",
            "attention": 50.0,
            "flow": 60.0,
            "signal_quality": 95.0,
            "power_alpha": 0.2,
            "power_beta": 0.3,
            "power_theta": 0.4,
        }
        for i in range(30)
    ]
    for dark in (True, False):
        assert render_brain_png({"AF3": 0.5}, 50, 50, dark=dark)[:4] == b"\x89PNG"
        spec_png = render_spectrogram_png(samples, 128, [f"c{i}" for i in range(14)], dark=dark)
        assert spec_png[:4] == b"\x89PNG"
        assert render_review_png(rows, [], dark=dark)[:4] == b"\x89PNG"
    brain_dark = render_brain_png({"AF3": 0.5}, 50, 50, dark=True)
    brain_light = render_brain_png({"AF3": 0.5}, 50, 50, dark=False)
    assert brain_dark != brain_light
    assert render_review_png(rows, [], dark=True) != render_review_png(rows, [], dark=False)


def test_palette_values_are_valid_hex():
    for palette in PALETTES.values():
        for key, value in palette.items():
            assert value.startswith("#") and len(value) == 7, f"{key}: {value}"
