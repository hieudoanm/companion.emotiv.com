# 10 — Implementation plan

## Done (prototype)

- [x] Real 14-channel Emotiv EPOC validation recordings at 128 Hz (`core.replay`, STEW/CC-BY)
- [x] Deterministic synthetic stream retained for controlled tests (`core.stream`)
- [x] Ring buffer + LSL backend boundary (`pylsl` optional)
- [x] Causal 1–45 Hz filtering, robust artifact clipping, and signal-quality estimation
- [x] Relative band power (delta→gamma) + four explainable indices
      (`core.metrics`)
- [x] QML UI: traces, metric cards, band bars, history charts, cortical map
- [x] Timed experiment protocol with continuous-performance task, baseline calibration, event markers, and JSON/NPZ export
- [x] Reproducible validation benchmark report (`scripts/run_benchmarks.py`)
- [x] Landing: proposal site, monochrome themes, `/blog` Markdown pipeline
- [x] Repo scaffold: pnpm+turbo workspace, husky/commitlint, CI, assets
      pipeline, install scripts

## Next (grant-funded)

- [ ] **Cortex/LSL live validation** — bind a real EPOC X via LSL, verify
      signal quality, impedance handling, chunk alignment (target: month 2)
- [ ] **Pilot study** — within-subjects n≈12–20; flow-inducing /
      overloaded / relaxed conditions + experience sampling; correlate
      indices with self-report (months 3–5)
- [ ] **Usability evaluation** — wear-time tolerance, perceived
      distraction, signal-quality degradation over 60+ min sessions
- [ ] **Cortex SDK backend** — direct `cortex` integration if LSL
      throughput/latency proves limiting
- [ ] **Artifact handling** — stronger bad-channel/blink rejection or ICA before
      band power (documented, not ML)

## Later

- [ ] Adaptive neurofeedback loop (index → task/break suggestion)
- [ ] Larger clinical-adjacent attention-regulation studies
- [ ] Optional trained model _alongside_ the heuristic indices — only if
      pilot data justifies it, and only as a clearly-labeled second
      opinion

## Sequencing rationale

The real-data replay pipeline de-risks everything downstream: acquisition shape,
filtering, metrics, experiment timing, and export are validated against actual
Emotiv recordings. The main unknown the grant must resolve is **live hardware
signal quality and contingent closed-loop feedback**. Pilot before
any model work — the heuristics either survive correlation with
self-report or they don't, and that answer shapes everything after.
