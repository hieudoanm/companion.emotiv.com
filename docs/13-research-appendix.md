# 13 — Research appendix

## Band-power → index heuristics

The four indices are deliberately simple, documented composites of
**relative** band power (each band's share of total 1 Hz+ power), which
makes them comparable across sessions and devices:

- **Attention** — frontal `beta/(alpha+theta)` ratio through a sigmoid.
  Rationale: beta marks active processing, alpha+theta mark idling/drowsy
  tone over frontal sites. The 0.45 midpoint and steepness (8) were chosen
  so typical engagement ratios land mid-scale.
- **Flow** — blends (a) proximity of attention to ~0.72 (the "just-right"
  challenge–skill zone), (b) occipital/frontal alpha _modulation_ ratio
  (internal absorption vs. external demand), (c) global beta. Weights
  0.48/0.32/0.20.
- **Cognitive load** — frontal theta share (effort/overload marker) plus
  a gamma term (binding). Weighted 0.68/0.32.
- **Relaxation** — global alpha dominance `alpha/(alpha+beta+0.35·theta)`.

Per-channel `channel_power = (beta+0.01)/(alpha+theta+0.02)` drives the
cortical activation map — high values = engaged tissue.

**Honesty note:** these are heuristics now benchmarked on real Emotiv EPOC
recordings, but they are not yet validated as measurements of subjective
attention or flow. The NeuroDiscovery pilot (experience sampling +
self-report correlation) exists precisely to test whether they survive
live contingent use — expect published effect sizes, not promises.

## Montage rationale

EPOC-X 14-electrode layout covers prefrontal (AF3/AF4/F3/F4/F7/F8/FC5/
FC6 — executive attention, workload) through sensorimotor to occipital
(O1/O2/P7/P8 — visual alpha, the relaxation/idling reference). Dry
electrodes trade SNR for wearability; relative band power is robust to
the slow drifts and gain differences dry contacts introduce.

## Prior art

- **Emotiv EPOC / Cortex** — the target hardware + SDK/LSL source.
- **LSL (Lab Streaming Layer)** — de-facto BCI transport; `pylsl`
  resolves `type=EEG` streams; OpenBCI/Muse/NeuroSky also expose LSL.
- **Muse / consumer EEG apps** — vendor-locked scores; this project is
  the open, inspectable counterpart.
- **Band-power neurofeedback literature** — theta/beta ratio training,
  alpha-theta protocols; our indices are a modern multi-index variant.

## Grant context (NeuroDiscovery 2027)

- Award: up to **$15,000 value** per project (hardware + software +
  support); combined pool $20,000.
- Deadline **January 15, 2027**; announcements February 15, 2027.
- Fit: human-performance/wellbeing track — EEG measurement of flow,
  attention, cognitive load with Emotiv hardware, SDKs, LSL; open
  outputs for the research community.
- Proposal draft lives at `packages/landing/blog/proposal.md`.
