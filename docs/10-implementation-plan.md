# 10 — Implementation plan

## Implemented foundation

- [x] Acquisition boundary, deterministic synthetic source, real-data replay,
      and optional LSL input.
- [x] Live Emotiv Cortex API client with hardware-free scripted-transport tests.
- [x] Real-time filtering, artifact detection, band-power metrics, feedback
      control, timing instrumentation, and benchmarking.
- [x] Versioned JSON experiment designs, CPT/n-back/oddball tasks, sham
      feedback, participants, statistics, and review rendering.
- [x] Open export formats: JSON, NPZ, CSV, BIDS-like TSV, EDF, PNG.
- [x] Sensor-informed 3D scalp visualization and spectrogram.
- [x] Localhost JSON API with queued commands and external markers.
- [x] Dependency-free OSC metric/command output.
- [x] Optional LSL EEG and metrics outlets.
- [x] Local-first content-hashed session archive and folder replication.
- [x] Static product landing site and blog.

## Near-term engineering

- [ ] Rich visual experiment designer for media stimuli and timeline editing.
- [ ] Persist integration settings across launches.
- [ ] Signed/notarized desktop bundles and release automation polish.
- [ ] Optional end-to-end encryption for archives before folder replication.
- [ ] Headless CLI session runner for laboratory automation.

## Validation roadmap

- [ ] Live-hardware eyes-open/eyes-closed alpha validation on supported
      headsets.
- [ ] Cortex timing comparison against LSL and exported event markers.
- [ ] Sham-controlled feasibility study using the shipped pilot protocol.
- [ ] Public validation data and reproducible analysis notebooks.

## Explicit non-goals

- Reimplementing proprietary Emotiv cloud models or claiming equivalence with
  vendor-validated metrics.
- Medical diagnosis or therapeutic claims.
- Centralized hosting of user neural data by this project.
