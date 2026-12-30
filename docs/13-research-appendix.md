# 13 — Research appendix

## Band-power → index heuristics

The primary indices are deliberately simple, documented composites of
**relative** band power (each band's share of total 1 Hz+ power), which makes
them comparable across sessions and devices:

- **Attention** — frontal `beta/(alpha+theta)` ratio through a sigmoid.
  Rationale: beta marks active processing, while alpha+theta mark idling or
  drowsy tone over frontal sites.
- **Flow** — blends proximity of attention to a moderate focused zone,
  occipital/frontal alpha modulation, and global beta.
- **Cognitive load** — frontal theta share plus a gamma term.
- **Relaxation** — global alpha dominance.

The export additionally includes Studio-style attention, engagement, interest,
excitement, stress, and relaxation summaries. Those summaries are transparent
local heuristics over the same exported features; the method and confidence are
stored in the session JSON.

**Honesty note:** these are research heuristics benchmarked on real Emotiv EPOC
recordings, not validated measurements of subjective states and not proprietary
vendor performance metrics. They must be validated against self-report,
behavior, and task context before strong interpretation.

## Montage rationale

The EPOC-style 14-electrode layout covers prefrontal sites (AF3/AF4/F3/F4/
F7/F8/FC5/FC6 — executive attention and workload) through sensorimotor and
occipital sites (O1/O2/P7/P8 — visual alpha and relaxation reference). Dry
electrodes trade signal-to-noise ratio for wearability; relative band power is
more robust to slow drifts and gain differences than absolute power.

## Visualization interpretation

The 3D visualization interpolates measured sensor topography across a scalp
surface. Electrode positions remain visible to distinguish measurement from
interpolation. It is not inverse source localization and must not be described
as activity in cortical tissue.

## Prior art and open ecosystem

- **Emotiv EPOC / Cortex** — compatible hardware and SDK/API source.
- **Lab Streaming Layer** — de-facto BCI transport used by many open tools;
  OpenBCI, Muse, and other systems also expose LSL.
- **EEGLAB, MATLAB, PsychoPy** — downstream analysis and experiment tools that
  can consume LSL or exported open formats.
- **Band-power neurofeedback literature** — theta/beta ratio training and
  alpha/theta protocols motivate the multi-index approach, but do not remove the
  need for local validation.

## Validation context

The validation path is deliberately incremental:

1. reproduce known spectral structure in bundled real recordings;
2. reproduce canonical eyes-open/eyes-closed alpha modulation on live hardware;
3. verify event timing and acquisition drift;
4. compare heuristic indices with behavior and self-report in sham-controlled
   within-subject protocols;
5. publish de-identified data and analysis code where consent permits.
