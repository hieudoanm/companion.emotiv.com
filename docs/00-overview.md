# 00 — Overview

## Vision

Emotiv Companion is a free and open-source EEG workstation for people who need
to record, inspect, experiment with, and integrate brain data without
surrendering control of that data to a subscription platform. It is inspired by
the major capability areas of Emotiv One — raw recording, experiment execution,
insight generation, 3D visualization, cloud synchronization, APIs, BCI-OSC, and
Lab Streaming Layer — but implements them as inspectable local-first open
source.

The project is intentionally explicit about scope. It interoperates with Emotiv
hardware through the Cortex API and LSL, but it is independent community
software: not affiliated with Emotiv, not a copy of proprietary models, and not
a medical or clinically validated product.

## Product principles

1. **Local-first.** Recording, review, analysis, export, API, OSC, and portable
   storage work without a cloud account. Users choose whether the archive is
   replicated through Syncthing, Dropbox, iCloud, a lab server, or nothing.
2. **Honest signal path.** Acquisition (`core.stream`/`core.cortex`), metrics
   (`core.metrics`), visualization (`core.viz`), experiment logic, and UI are
   separate. Every metric is documented as a function of exported spectral
   features.
3. **Works without hardware.** Bundled CC-BY Emotiv EPOC recordings and a
   deterministic synthetic source make development and tests reproducible.
   Replay is validation data, not contingent feedback.
4. **Interoperate, do not lock in.** EDF, BIDS-like TSV, CSV, NPZ, JSON,
   localhost HTTP JSON, OSC, and LSL are preferred over proprietary silos.
5. **No silent failure.** Missing streams, artifacts, short metric windows, API
   failures, and non-contingent replay are surfaced plainly.

## Platform scope

| Area          | Emotiv Companion scope                                                                                    |
| ------------- | --------------------------------------------------------------------------------------------------------- |
| Recording     | Raw EEG acquisition through Cortex or replay, event markers, real-time traces, quality/artifact telemetry |
| Experiments   | Versioned JSON protocols, phases, feedback/sham arms, CPT/n-back/oddball tasks, participant registry      |
| Insights      | Transparent local heuristic summaries and statistical review; no opaque cloud inference                   |
| Visualization | Multichannel EEG, band power, spectrogram, sensor-informed 3D scalp topography                            |
| Storage       | Open export formats plus a content-hashed user-controlled archive                                         |
| API           | Loopback JSON API for status, metrics, events, markers, and queued session control                        |
| BCI-OSC       | Standard OSC UDP metric and command output                                                                |
| LSL           | EEG input boundary plus optional EEG/metric outlets                                                       |

## Out of scope

- Clinical diagnosis, medical claims, or therapeutic efficacy claims.
- Proprietary EmotivIQ models, managed cloud infrastructure, or commercial
  support.
- Inverse source localization claims from scalp-sensor visualizations.
- Uploading or training on neural data without an explicit user-controlled
  backend.

## Target users

| Persona               | Need                                                        | Pain today                                                                       |
| --------------------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------- |
| EEG/BCI researcher    | Reproducible consumer-EEG acquisition and export            | Vendor tools and analysis pipelines are often disconnected or subscription-bound |
| Open-source developer | Local APIs, OSC, and LSL for creative/research applications | Hardware SDKs rarely provide a complete open workstation                         |
| UX/product researcher | Experiment execution and interpretable session summaries    | Cloud-centric tools can be hard to inspect or deploy offline                     |
| Quantified-self user  | Control over personal neural data                           | Consumer apps commonly require accounts and opaque scores                        |
