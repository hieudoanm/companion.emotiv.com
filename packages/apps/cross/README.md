# Emotiv Companion Desktop

Real-time EEG neurofeedback and visualization for attention and flow regulation
— a PySide6/QtQuick desktop application built as an Emotiv NeuroDiscovery Grant
prototype.

![Application overview](qt/screenshots/dark/00-contact-sheet.png)

## What it does

- **Closed-loop neurofeedback** — baseline-normalised, artifact-gated feedback
  on attention, engagement, alpha relaxation, or flow targets, with sham (yoked)
  feedback for single-blind controlled designs
- **Live Emotiv hardware** via the Cortex API, plus hardware-free **real-data
  replay** of bundled 14-channel Emotiv EPOC recordings (CC-BY STEW workload
  dataset)
- **Versioned experiment designs** in JSON — baseline → feedback → rest →
  transfer protocols, go/no-go CPT, 2-back, and visual oddball tasks, a
  participant registry, and the classic eyes-open/eyes-closed Berger-effect
  validation protocol
- **Analysis and interoperability** — phase-shaded session review with effect
  sizes, time-frequency spectrograms, acquisition-timing jitter statistics, and
  exports to JSON/NPZ/CSV, BIDS-like TSV, and EDF
- **Light and dark themes**, fully palette-switched including the
  Python-rendered figures

See [`qt/README.md`](qt/README.md) for the full feature documentation,
architecture notes, and hardware setup.

## Install

### Prebuilt bundles (GitHub Releases)

| Artifact                             | Platform              | Notes                                                               |
| ------------------------------------ | --------------------- | ------------------------------------------------------------------- |
| `Emotiv Companion-*-macos.dmg`       | macOS (Apple Silicon) | Drag to Applications. Unsigned — right-click → Open on first launch |
| `Emotiv Companion-*-windows-x64.exe` | Windows x64           | Portable single-file executable, no install required                |
| `Emotiv Companion-*-windows-x64.msi` | Windows x64           | Per-machine installer with Start Menu shortcut                      |

Bundles are built by CI on every push to `master` (as workflow artifacts) and
attached to GitHub Releases on version tags. They are unsigned; Windows
SmartScreen and macOS Gatekeeper will warn on first launch.

### curl installer (builds from source)

```bash
curl -fsSL https://raw.githubusercontent.com/hieudoanm/companion.emotiv.com/master/scripts/install.sh | sh
```

### From source

```bash
cd packages/apps/cross/qt
uv sync --group dev
uv run open-emotiv
```

The application starts in real-data replay mode. Prerecorded replay validates
the end-to-end software path but is **not contingent neurofeedback** — connect
live hardware (Settings → Live Emotiv hardware) for contingent feedback.

## Layout

- [`qt/`](qt/) — the application: PySide6 shell, QML scene, scientific core
  (`stream`, `metrics`, `feedback`, `artifacts`, `experiment`, `tasks`, `study`,
  `review`, `stats`, `export`, `spectrogram`, `cortex`)
- `qt/experiments/` — shipped experiment designs (JSON)
- `qt/packaging/windows/Product.wxs` — WiX v5 authoring for the MSI installer
- `qt/open-emotiv.spec` — PyInstaller spec shared by all platforms
- `qt/screenshots/{dark,light}/` — captured themed screenshot series
- `qt/videos/` — numbered mp4 recordings of the e2e test flows

## Development

```bash
cd packages/apps/cross/qt

make test     # unit + integration + e2e (e2e records mp4s into videos/)
make lint     # ruff
make bench    # validation benchmarks -> benchmarks/
make bundle   # PyInstaller -> dist/ (.app on macOS, onedir + portable .exe on Windows)
```

## Continuous integration

- **CI — Desktop** (`.github/workflows/ci-desktop.yaml`) — lint, test matrix
  (Linux/macOS/Windows × Python 3.12/3.13), wheel packaging, benchmark run,
  screenshot smoke test, and installable bundle builds for macOS (.dmg) and
  Windows (.exe + .msi) as artifacts
- **CI — Release** (`.github/workflows/ci-release.yaml`) — on `v*` tags:
  verifies the tag matches `pyproject.toml`, rebuilds all bundles, and publishes
  a GitHub Release with the artifacts attached

Cutting a release:

```bash
# bump version in qt/pyproject.toml first, then:
git tag v0.0.2 && git push origin v0.0.2
```

## Scientific caveat

This is a research prototype. Neurofeedback efficacy for attention/flow
regulation is an open research question; the software implements the measurement
and experimental infrastructure, not a validated clinical intervention.
