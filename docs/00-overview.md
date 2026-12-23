# 00 — Overview

## Vision

emotive.eeg is a real-time EEG neurofeedback prototype that estimates
attention, flow, cognitive load, and relaxation from a 14-channel EEG stream
and presents them in an interface usable during actual work — not in a lab.
It is being built as an **Emotiv NeuroDiscovery Grant 2027** project: the
current real-data replay pipeline proves the full signal path end to end,
and the grant provides the EPOC X hardware plus Cortex/LSL access needed to
replace prerecorded validation data with live, contingent recordings.

The thesis: consumer dry-electrode EEG trades channel count and signal
fidelity for **ecological validity** — hours of wearable recording during
real work, meetings, and days, which laboratory rigs cannot provide. What it
lacks in precision it makes up in context.

## Product principles

1. **Honest signal path.** Acquisition (`core.stream`), metrics
   (`core.metrics`), and UI (QML/controllers) are strictly separated. Every
   index is a documented, explainable function of relative band power — no
   opaque model claims.
2. **Works without hardware.** Bundled CC-BY Emotiv EPOC recordings plus a
   deterministic synthetic test source mean the app, tests, benchmarks, and
   demos run anywhere. Hardware is an acquisition backend, not a dependency.
3. **Designed for wear-time, not demos.** The UI must stay legible and
   calm during 60+ minute sessions: high-contrast traces, no motion
   gimmicks, no blocking work on the GUI thread.
4. **Open by default.** MIT-licensed, plain-Markdown docs and blog, the
   acquisition boundary published so other NeuroDiscovery researchers can
   reuse the pipeline.
5. **No silent failure.** If the stream stalls, the LSL inlet is missing, or
   a metric window is too short, the UI says so — it never shows a
   plausible-looking frozen number.

## Target users

| Persona                       | Need                                              | Pain today                                                            |
| ----------------------------- | ------------------------------------------------- | --------------------------------------------------------------------- |
| EEG/BCC researcher            | Validate consumer-EEG indices against self-report | Lab rigs are tethered; consumer headsets have no open metric pipeline |
| Quantified-self user          | See attention/flow during real work               | Consumer apps show raw power or vendor-locked scores                  |
| Neurofeedback clinician       | Explore state estimation before clinical claims   | Clinical qEEG is expensive and lab-bound                              |
| Grant reviewer / collaborator | Reproduce and extend the pipeline                 | Most prototypes are closed or synthetic-only demos                    |

## Scope

**In scope:** PySide6/QML desktop app (signal traces, band-power bars,
session trends, cortical activation map); pluggable acquisition
(real-data replay → LSL → Cortex); four explainable metric indices; static-export
landing site with project docs and blog; uv/pnpm install scripts.

**Out of scope (for now):** clinical claims or diagnosis, multi-user/cloud
sync, mobile, advanced artifact rejection beyond the current causal filtering and robust clipping, and any trained ML model — the grant pilot
(n ≈ 12–20, experience sampling) exists to _validate_ the heuristic
indices, not to replace them yet.
