# 01 — Requirements

## Functional requirements

| ID   | Requirement                                                                                                                                         |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| FR-1 | Stream 14 channels (EPOC-X-style montage: AF3/F7/F3/FC5/T7/P7/O1/O2/P8/T8/FC6/F4/F8/AF4) at 128 Hz in 16-sample chunks                              |
| FR-2 | Provide deterministic real-data replay and synthetic test sources so the app runs without hardware                                                  |
| FR-3 | Provide an LSL acquisition backend (`pylsl` optional extra) that binds the first EEG stream                                                         |
| FR-4 | Compute relative band power for delta (1–4), theta (4–8), alpha (8–13), beta (13–30), gamma (30–45) Hz                                              |
| FR-5 | Derive four 0–100 indices: attention, flow, cognitive load, relaxation — each a documented formula over band power                                  |
| FR-6 | Render live multi-channel traces, per-band bars, attention/flow history, and a cortical activation map (Matplotlib → PNG → QML image provider)      |
| FR-7 | Run a timed baseline/feedback/rest/transfer experiment with a continuous-performance task, event markers, baseline calibration, and JSON/NPZ export |
| FR-8 | Landing site: static export, open platform overview + blog (Markdown in `packages/landing/blog/`), GitHub Pages deploy                              |
| FR-9 | Install paths: `install-local.sh` (uv tool / source run) and `install.sh` (curl → tarball → local install)                                          |

## Open platform requirements

| ID    | Requirement                                                                                     |
| ----- | ----------------------------------------------------------------------------------------------- |
| OPR-1 | Expose status, metrics, events, markers, and queued session control through a loopback JSON API |
| OPR-2 | Emit performance metrics and command events through OSC without a proprietary bridge            |
| OPR-3 | Provide optional LSL EEG and metric outlets in addition to the LSL input boundary               |
| OPR-4 | Store published exports in a portable content-hashed archive controlled by the user             |
| OPR-5 | Include transparent insight methods and confidence metadata in session exports                  |

## Non-functional requirements

| ID    | Requirement                                                                                                                        |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | GUI stays responsive at 128 Hz × 14 ch — acquisition on a worker path, metrics on bounded windows, brain render off the paint path |
| NFR-2 | Metrics are pure functions of a window + sampling rate — unit-testable without Qt or hardware                                      |
| NFR-3 | Deterministic bundled recordings and fixed-seed synthetic source for reproducible tests, benchmarks, and demos                     |
| NFR-4 | No network access required at runtime; LSL resolves on localhost only                                                              |
| NFR-5 | Landing must build as a fully static export (`output: "export"`) — no API routes, no server runtime                                |
| NFR-6 | Everything runs from `uv sync` / `pnpm install` — no system-level Python or Node setup beyond uv and Node 26                       |
| NFR-7 | Documentation and code comments must let a reviewer trace any displayed number back to its formula                                 |

## Constraints

- PySide6/QtQuick only — no second GUI framework.
- Band-power heuristics are _estimates_, not clinical measurements; the UI and
  docs must not imply medical validity.
- The acquisition boundary must stay swappable: adding another hardware or
  network source must not touch metrics or QML.
