# Validation benchmark results

Generated: `2026-12-30T17:12:12Z`  
Passed: **31/31** in 0.407 s

| Benchmark                                  |                                                    Value |                                                       Target | Result |
| ------------------------------------------ | -------------------------------------------------------: | -----------------------------------------------------------: | ------ |
| Filter sub-band attenuation                |                                   0.0017 amplitude ratio |                                                     0.0–0.02 | PASS   |
| Filter alpha pass-band retention           |                                      1.0 amplitude ratio |                                                    0.95–1.05 | PASS   |
| Spectral alpha recovery                    |                                       1.0 relative power |                                                       > 0.95 | PASS   |
| STEW low recording contract                |                                           19200×14 shape |                                              19200×14 finite | PASS   |
| STEW low artifact exposure                 |                                          0.0673 fraction |                                                     measured | PASS   |
| STEW high recording contract               |                                           19200×14 shape |                                              19200×14 finite | PASS   |
| STEW high artifact exposure                |                                          0.0683 fraction |                                                     measured | PASS   |
| Replay chunk contract                      |                                (16, 14) samples×channels |                                                        16×14 | PASS   |
| Replay circular continuity                 |                                             True boolean |                                                         true | PASS   |
| Experiment phase machine                   | baseline,feedback_1,rest,feedback_2,transfer phase order |                 baseline,feedback_1,rest,feedback_2,transfer | PASS   |
| Continuous-performance target rate         |                                           0.161 fraction |                                                    0.15–0.30 | PASS   |
| Continuous-performance miss accounting     |                                             True boolean |                                       true without responses | PASS   |
| Artifact detector specificity              |                                          100.0 quality % |                                  clean signal ≥ 99, no flags | PASS   |
| Artifact detector sensitivity              |                                           65.8 quality % |                                         400 µV spike flagged | PASS   |
| Feedback loop reward rises when reinforced |                                              0.72 reward |                    > 0 after sustained above-threshold input | PASS   |
| Feedback artifact gating freezes reward    |                                             True boolean |                                                         true | PASS   |
| Eyes-closed alpha sensitivity              |                              1.253 occipital alpha ratio |                           > 1.15 for a 2x amplitude increase | PASS   |
| STEW alpha measurement stability           |                              0.0355 relative alpha power |           finite, positive, physiological order of magnitude | PASS   |
| N-back task contract                       |                                             True boolean |                 targets generated over 112 simulated seconds | PASS   |
| Oddball no-consecutive-deviants constraint |                                             True boolean |                                                         true | PASS   |
| EDF export binary structure                |                                             True boolean |                   header + 4 s × 14 ch × 128 samples × int16 | PASS   |
| Cohen's d correctness                      |                                       10.473 effect size |                                     ≈ 7.3 for 15-point shift | PASS   |
| Pearson correlation correctness            |                                                    1.0 r |                                                    1.0 exact | PASS   |
| Literature workload index STEW contrast    |                                    1.07 raw ratio points |  > 0.3 — Gevins frontal-theta/parietal-alpha rises with load | PASS   |
| Literature arousal index STEW contrast     |                                   0.318 raw ratio points |         > 0.1 — beta/alpha activation rises with task demand | PASS   |
| FAA sign recovery                          |                                           0.49 log units |                       > 0 for 2x alpha amplitude on F4 vs F3 | PASS   |
| Engagement index monotonicity              |                                             True boolean | raw beta/(alpha+theta) rises across 2/6/12 µV beta injection | PASS   |
| STEW alpha peak within canonical range     |                                                 11.12 Hz |                                                         7–14 | PASS   |
| Coherence driven-vs-noise discrimination   |                                               6.86 ratio |                                                          > 3 | PASS   |
| STEW workload cognitive-load contrast      |                                             21.19 points |                                                         > 10 | PASS   |
| STEW workload attention contrast           |                                             24.94 points |                                                         > 10 | PASS   |

## Limitations

- Prerecorded replay is not contingent neurofeedback.
- Artifact handling is intentionally simple and does not replace manual/ICA
  cleaning.
- Attention and flow indices are prototype composites, not validated clinical
  measures.
