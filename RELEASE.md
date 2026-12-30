# open.emotiv — releases

Version-tagged GitHub Releases carry the installable **desktop workstation**
artifacts (macOS and Windows bundles) built by `ci-release.yaml`. Cutting a
release is a tag push — the tag version must match
`packages/apps/cross/qt/pyproject.toml`:

```bash
git tag v0.0.1 && git push origin v0.0.1
```

The fastest way in is the source installer — it downloads the repository and
builds the desktop app locally with `uv`:

```bash
curl -fsSL https://raw.githubusercontent.com/hieudoanm/open.emotiv/master/scripts/install.sh | sh
```

The landing site at
[hieudoanm.github.io/open.emotiv](https://hieudoanm.github.io/open.emotiv/)
always reflects `master` — it deploys continuously, no release needed.

## open.emotiv vs Emotiv One

Feature comparison against the commercial
[Emotiv One](https://www.emotiv.com/emotiv-one) subscription (accessed December
2026; Emotiv One is priced per headset, billed yearly, and EmotivIQ/model/API
analysis is metered in tokens):

| Area                   | Emotiv One                                                                                                             | open.emotiv                                                                                                                                                                                                                                                                                                                                                             |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cost                   | $49/month per headset billed yearly ($588/year Individual); Lab from $588/year; Enterprise $1,068/year; non-refundable | Free — MIT license, no account, no tokens, no subscription                                                                                                                                                                                                                                                                                                              |
| License                | Proprietary EULA; closed source                                                                                        | MIT open source — inspect, fork, and modify every layer                                                                                                                                                                                                                                                                                                                 |
| Recording and export   | EmotivPRO raw EEG recording, viewing, and export                                                                       | Live Cortex recording, replay, markers, annotations, motion capture, quality monitoring, CSV/NPZ/EDF/BIDS-like export — unmetered                                                                                                                                                                                                                                       |
| Experiments            | Emotiv Studio experiment builder with media stimuli; requires consent to cloud brain-data processing                   | Versioned local JSON protocols, time-locked media stimulus presentation (text/image), counterbalanced/randomized ordering, CPT/n-back/oddball tasks, sham arms, participant registry — fully offline                                                                                                                                                                    |
| Analysis               | Per-stimulus response analysis and creative A/B testing in the cloud; post-session annotation; processing pipelines    | Per-stimulus response profiles, A/B variant comparison with Cohen's d effect sizes, epoching/ERP analysis with artifact rejection, post-session annotations, local batch pipeline, self-contained HTML reports, Welch PSD explorer with individual alpha peak, power-weighted coherence, longitudinal cross-session learning trends with cohort aggregation — no upload |
| AI insights            | EmotivIQ proprietary cloud models, metered in tokens; with consent, user data trains Emotiv models                     | Peer-reviewed literature indices (engagement/workload/fatigue/approach-withdrawal/arousal) with citations and validation benchmarks, plus transparent composites — unmetered, but **not vendor-validated**                                                                                                                                                              |
| 3D visualization       | BrainViz real-time 3D brain activity                                                                                   | Interactive sensor-informed 3D scalp activity: drag-to-rotate mesh, per-band (delta–gamma) decomposition — no source-localization claims                                                                                                                                                                                                                                |
| Cloud                  | Hosted Emotiv Cloud storage and sync                                                                                   | Content-hashed local archive; replicate through Syncthing, Dropbox, iCloud, or lab storage you control                                                                                                                                                                                                                                                                  |
| API                    | Cloud API, metered in tokens                                                                                           | Loopback JSON API for status, metrics, events, session control, and markers — unlimited                                                                                                                                                                                                                                                                                 |
| BCI-OSC                | Included                                                                                                               | Pure-Python OSC UDP output for metrics and mental-command events                                                                                                                                                                                                                                                                                                        |
| LSL                    | Included                                                                                                               | LSL input plus optional EEG and metric outlets (`pylsl` extra)                                                                                                                                                                                                                                                                                                          |
| Data privacy           | Studio and EmotivIQ features require cloud processing; contributed data may train proprietary models                   | Neural data never leaves the machine by default; no telemetry, no training on user data                                                                                                                                                                                                                                                                                 |
| Mobile                 | PRO Mobile/Tablet apps, cloud-account pairing                                                                          | Zero-install web companion served by the desktop over the LAN: live metrics/indices/band power/events/marker drops, URL-token pairing — no app store, no account                                                                                                                                                                                                        |
| Validation and support | Vendor-validated proprietary models, commercial support, admin console                                                 | Community software without warranty; research-honest indices labelled as unvalidated heuristics                                                                                                                                                                                                                                                                         |
| Hardware               | Emotiv headsets                                                                                                        | Emotiv headsets through Cortex, any LSL EEG source, plus bundled hardware-free replay                                                                                                                                                                                                                                                                                   |

open.emotiv does not replicate Emotiv's validated proprietary models, managed
cloud infrastructure, warranty, or commercial support. It trades those for
inspectability, privacy, permanence, and zero cost.
