---
title: 'Emotiv EEG: real-time neurofeedback for attention and flow'
date: 2026-12-23
description:
  'NeuroDiscovery Grant 2027 proposal — wearable EEG neurofeedback that tracks
  attention, flow, cognitive load, and relaxation during real work.'
---

# Proposal: Real-Time EEG Neurofeedback for Attention and Flow

**Applicant:** Hieu Doan **Program:** Emotiv NeuroDiscovery Grants 2027
**Requested support:** EPOC X headset, EmotivPRO license, Cortex API / LSL
access

## Abstract

We propose to extend **Emotive EEG**, an open-source desktop neurofeedback
prototype, into a validated ambulatory measurement tool for attention and flow
states. The system streams 14-channel EEG from an Emotiv EPOC X, computes
interpretable band-power indices (attention, flow, cognitive load, relaxation)
in real time, and renders them in a non-intrusive desktop interface designed for
use during actual work — not in a lab. The grant request covers the EPOC X
hardware and Emotiv software/SDK access needed to replace our current
prerecorded validation data with live recordings and to run a pilot study
correlating EEG-derived indices with self-report flow measures.

## Background and significance

Flow — deep, effortless engagement — is among the most studied and least
reliably measured psychological states. Self-report instruments (e.g., the Flow
Short Scale) are retrospective and susceptible to memory bias. Performance
metrics capture output but not the quality of attention producing it. EEG offers
a complementary, temporally precise channel: frontal midline theta indexes
cognitive control, posterior alpha indexes disengagement, and beta/gamma reflect
active processing.

The barrier has been ecological validity. Laboratory-grade EEG is tethered,
expensive, and induces "lab effects" that distort the very states researchers
want to observe. Consumer dry-electrode headsets invert this trade-off: lower
channel counts and signal fidelity, but wearable for hours during real work,
meetings, and daily routines. The EPOC X's 14-electrode montage (AF3/F7/F3/FC5
through FC6/F4/F8/AF4) covers the prefrontal and sensorimotor regions most
relevant to attention and cognitive-load estimation.

Our prototype already demonstrates the full signal path: a 128 Hz acquisition
layer (currently real-data replay, architected for Cortex/LSL), causal
filtering, band-power decomposition into delta/theta/alpha/beta/gamma, and four
real-time indices mapped to established EEG heuristics. What it lacks is live
hardware validation and contingent feedback — precisely what this grant
provides.

## Objectives and methods

**Objective 1 — Live acquisition.** Integrate the EPOC X via the Cortex API or
Lab Streaming Layer into `core/stream.py`, replacing prerecorded replay behind
the existing abstraction. Deliverable: a working end-to-end pipeline from
headset to metrics, published as open source.

**Objective 2 — Metric validation.** Run a within-subjects pilot (n ≈ 12–20) in
which participants perform knowledge-work tasks under three conditions:
flow-inducing (matched challenge–skill), overloaded (time pressure +
interruptions), and relaxed (low-demand reading). We will collect continuous EEG
alongside periodic experience-sampling prompts (short flow/focus ratings on a
1–7 scale). Analysis will test whether our composite indices — particularly the
attention and flow scores — discriminate between conditions and correlate with
self-report.

**Objective 3 — Usability evaluation.** Because the tool is intended for
real-world use, we will measure comfort and intrusiveness: wearing-time
tolerance, perceived distraction, and signal quality degradation over sessions
exceeding 60 minutes. This directly addresses the dry-electrode comfort question
that determines whether ambulatory EEG is practical outside the lab.

**Objective 4 — Open documentation.** Publish the acquisition integration,
metric definitions, and pilot protocol so other NeuroDiscovery researchers can
reuse the pipeline.

## Outcomes and impact

- A validated, open-source recipe for turning consumer EEG into interpretable
  attention/flow metrics — reusable by the clinical, performance, and BCI
  communities the program targets.
- Empirical evidence on whether dry-electrode consumer EEG can support state
  estimation well enough for neurofeedback, and honest documentation of where it
  cannot.
- A foundation for follow-on work: adaptive neurofeedback loops (the "flow"
  index driving real-time task or break suggestions) and larger
  clinical-adjacent studies of attention regulation.

## Personnel and facilities

The project is a solo research-and-engineering effort by the applicant, with the
Qt desktop app already built and validated on real Emotiv EPOC recordings (timed
experiment protocol, continuous-performance task, metrics, signal visualization,
benchmarks, and cortical activation maps). Development uses Python/PySide6,
NumPy/SciPy-style DSP, and standard experimental-design methods. No wet-lab
facilities are required; data collection occurs in ordinary work environments by
design.

## Budget and timeline

| Item                                              | Value                                          |
| ------------------------------------------------- | ---------------------------------------------- |
| Emotiv EPOC X headset                             | ~$800                                          |
| EmotivPRO / Cortex API / LSL licenses and support | ~$1,500                                        |
| Participant compensation (pilot study)            | ~$600                                          |
| **Total requested**                               | **~$2,900** (within the $15,000 award ceiling) |

| Milestone                                    | Target     |
| -------------------------------------------- | ---------- |
| Cortex/LSL integration + live validation     | Month 2    |
| Pilot data collection                        | Months 3–5 |
| Analysis, documentation, open-source release | Months 5–8 |

## Alignment with the program

This proposal sits squarely in the program's human-performance and wellbeing
track — EEG-based measurement of flow, attention, and cognitive load using
Emotiv hardware, SDKs, and LSL, with open outputs that other researchers can
build on. The work is collaborative by design (open-source pipeline, published
protocol) and addresses a measurement gap that currently limits both
neuroscience and practical wellbeing tooling.
