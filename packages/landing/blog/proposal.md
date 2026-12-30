---
title:
  'Emotiv Companion: an open EEG workstation for inspectable neurotechnology'
date: 2026-12-30
description:
  'Why Emotiv Companion is becoming a free and open-source, local-first
  alternative to the major capability areas in Emotiv One.'
---

# Emotiv Companion: an open EEG workstation

Modern consumer EEG software is powerful but often subscription-bound,
cloud-mediated, and difficult to inspect. **Emotiv Companion** is an independent
MIT-licensed project that implements the major workstation capabilities
researchers need while keeping the signal path, metrics, storage, and
integrations open.

## What the platform includes

- **Raw EEG recording and review** — live Emotiv Cortex acquisition,
  hardware-free EPOC replay, event markers, signal-quality monitoring, and open
  exports.
- **Experiment design and execution** — versioned JSON protocols, cognitive
  tasks, sham-controlled feedback arms, and pseudonymous participant management.
- **Local insights** — transparent attention, engagement, stress, relaxation,
  interest, and excitement heuristics computed on the user's machine. The method
  and confidence are exported with every session.
- **Real-time visualization** — multichannel traces, band power, spectrograms,
  and sensor-informed 3D scalp activity. The visualization is topographic, not
  source localization.
- **Open interoperability** — localhost JSON API, pure-Python OSC output, and
  Lab Streaming Layer input/output for EEGLAB, MATLAB, PsychoPy, creative-coding
  tools, and lab equipment.
- **User-controlled storage** — a content-hashed portable session archive that
  can be replicated through Syncthing, Dropbox, iCloud, or a lab file server. No
  cloud account is required.

## What it does not claim

Emotiv Companion is not affiliated with Emotiv and does not reproduce
proprietary cloud models, managed support, or commercially validated performance
metrics. Replay mode is explicitly non-contingent. The local insight metrics are
documented heuristics, not clinical or vendor-validated measurements.

That distinction is the point: the project is a foundation for inspectable
neurotechnology. Researchers can audit every transformation, replace acquisition
backends, export data into open formats, and validate the metrics against their
own protocols.

## Next steps

The immediate roadmap is live-hardware validation, stronger experiment
authoring, richer media stimuli, and reproducible community protocols.
Contributions are welcome across signal processing, Qt/QML, experiment design,
documentation, and validation studies.
