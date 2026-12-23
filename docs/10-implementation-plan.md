# 10 — Implementation plan

## Done (prototype)

- [x] Deterministic 14-channel synthetic stream at 128 Hz (`core.stream`)
- [x] Ring buffer + LSL backend boundary (`pylsl` optional)
- [x] Relative band power (delta→gamma) + four explainable indices
      (`core.metrics`)
- [x] QML UI: traces, metric cards, band bars, history charts, cortical map
- [x] Landing: proposal site, monochrome themes, `/blog` Markdown pipeline
- [x] Repo scaffold: pnpm+turbo workspace, husky/commitlint, CI, assets
      pipeline, install scripts

## Next (grant-funded)

- [ ] **Cortex/LSL live validation** — bind a real EPOC X via LSL, verify
      signal quality, impedance handling, chunk alignment (target: month 2)
- [ ] **Session export** — CSV/JSON dump of metric histories + band power
      for offline analysis (needed by the pilot)
- [ ] **Pilot study** — within-subjects n≈12–20; flow-inducing /
      overloaded / relaxed conditions + experience sampling; correlate
      indices with self-report (months 3–5)
- [ ] **Usability evaluation** — wear-time tolerance, perceived
      distraction, signal-quality degradation over 60+ min sessions
- [ ] **Cortex SDK backend** — direct `cortex` integration if LSL
      throughput/latency proves limiting
- [ ] **Artifact handling** — basic bad-channel/blink rejection before
      band power (documented, not ML)

## Later

- [ ] Adaptive neurofeedback loop (index → task/break suggestion)
- [ ] Larger clinical-adjacent attention-regulation studies
- [ ] Optional trained model _alongside_ the heuristic indices — only if
      pilot data justifies it, and only as a clearly-labeled second
      opinion

## Sequencing rationale

The synthetic pipeline de-risks everything downstream: metrics are
validated by construction, the UI is exercised daily, and the only unknown
the grant must resolve is **real-hardware signal quality**. Pilot before
any model work — the heuristics either survive correlation with
self-report or they don't, and that answer shapes everything after.
