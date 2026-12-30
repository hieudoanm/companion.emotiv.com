# Emotiv Companion

**Emotiv Companion** is a free and open-source, local-first EEG workstation for
Emotiv-compatible research and brain-computer-interface experimentation. It is
inspired by the major capability areas of Emotiv One — recording, experiment
execution, insights, 3D visualization, cloud synchronization, APIs, BCI-OSC, and
Lab Streaming Layer — while keeping every layer inspectable and portable.

Emotiv Companion is independent community software. It is not affiliated with or
endorsed by Emotiv, does not include proprietary Emotiv models, and does not
make clinical or vendor-validated performance-metric claims.

## Screenshots

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="packages/apps/cross/qt/screenshots/dark/03-live-established.png">
  <source media="(prefers-color-scheme: light)" srcset="packages/apps/cross/qt/screenshots/light/03-live-established.png">
  <img alt="Live session — real-time EEG, brain visualization, spectrogram, band power, and study protocol" src="packages/apps/cross/qt/screenshots/dark/03-live-established.png">
</picture>

_Live session — raw EEG traces, sensor-informed brain visualization,
time-frequency spectrogram, band power, metric trajectories, and the study
protocol timeline._

<table>
  <tr>
    <td width="50%">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="packages/apps/cross/qt/screenshots/dark/08-analysis-page.png">
        <source media="(prefers-color-scheme: light)" srcset="packages/apps/cross/qt/screenshots/light/08-analysis-page.png">
        <img alt="Analysis — statistical review, ERPs, stimulus responses, annotations" src="packages/apps/cross/qt/screenshots/dark/08-analysis-page.png">
      </picture>
    </td>
    <td width="50%">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="packages/apps/cross/qt/screenshots/dark/09-builder-page.png">
        <source media="(prefers-color-scheme: light)" srcset="packages/apps/cross/qt/screenshots/light/09-builder-page.png">
        <img alt="Builder — visual experiment designer with validation and design hints" src="packages/apps/cross/qt/screenshots/dark/09-builder-page.png">
      </picture>
    </td>
  </tr>
  <tr>
    <td><em>Analysis — statistical review, ERP figures, phase statistics, annotations.</em></td>
    <td><em>Builder — visual experiment designer with validation errors and design hints.</em></td>
  </tr>
  <tr>
    <td width="50%">
      <img alt="Longitudinal analysis — cross-session learning trajectories, trend slopes, cohort aggregation" src="packages/apps/cross/qt/screenshots/longitudinal-analysis.png">
    </td>
    <td width="50%">
      <img alt="Settings — mobile companion pairing URL, participants, experiment design" src="packages/apps/cross/qt/screenshots/mobile-companion.png">
    </td>
  </tr>
  <tr>
    <td><em>Longitudinal — cross-session learning trajectories, meaningfulness-gated trend slopes, cohort aggregation.</em></td>
    <td><em>Settings — mobile companion LAN pairing, participant registry, experiment design.</em></td>
  </tr>
  <tr>
    <td width="50%">
      <img alt="Media stimulus presentation — time-locked creative exposure overlaid on the live session" src="packages/apps/cross/qt/screenshots/live-stimulus.png">
    </td>
    <td width="50%">
      <img alt="Mobile companion web app — live metrics, literature indices, band power, events, marker drops" src="packages/apps/cross/qt/screenshots/mobile-web.png">
    </td>
  </tr>
  <tr>
    <td><em>Studio — media stimulus presentation time-locked to the EEG record, with literature indices live above.</em></td>
    <td><em>Mobile companion — the actual zero-install web app: live gauges, cited indices, band power, events, marker drops.</em></td>
  </tr>
  <tr>
    <td width="50%">
      <img alt="Spectral analysis — ERP butterfly plot and Welch power spectral density explorer with alpha peak" src="packages/apps/cross/qt/screenshots/analysis-spectral.png">
    </td>
    <td width="50%">
      <img alt="Coherence analysis — spectral explorer and power-weighted alpha coherence matrix" src="packages/apps/cross/qt/screenshots/analysis-coherence.png">
    </td>
  </tr>
  <tr>
    <td><em>Spectral depth — ERP butterfly plot with canonical component measurement, Welch PSD explorer, individual alpha peak.</em></td>
    <td><em>Connectivity — power-weighted alpha coherence matrix, validated 6.9× driven-vs-noise discrimination on real data.</em></td>
  </tr>
</table>

Full contact sheets in both themes:
[`screenshots/dark`](packages/apps/cross/qt/screenshots/dark/00-contact-sheet.png)
·
[`screenshots/light`](packages/apps/cross/qt/screenshots/light/00-contact-sheet.png)
— regenerate from `packages/apps/cross/qt` with
`uv run python scripts/screenshot.py --theme dark|light`.

## Platform map

| Emotiv One area | Emotiv Companion implementation                                                                                                                                                                                                                       | Status                              |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| EmotivPRO       | Live Cortex raw-EEG recording, replay source, live/post-session markers and annotations, motion (IMU) capture, epoching/ERP analysis, batch HTML reports, CSV/NPZ/EDF/BIDS-like export                                                                | Implemented foundation              |
| Emotiv Studio   | Visual in-app experiment builder, versioned JSON experiment protocols, time-locked media stimulus presentation, counterbalanced randomization, per-stimulus response profiles, A/B variant comparison, CPT/n-back/oddball tasks, participant registry | Implemented foundation              |
| EmotivIQ        | Literature-derived indices with citations — engagement (Pope 1995), workload (Gevins 2003), fatigue (Jap 2009), frontal alpha asymmetry (Davidson 1998), arousal — validated against real-data contrasts, plus transparent composite heuristics       | Implemented, not vendor-validated   |
| BrainViz        | Interactive sensor-informed 3D scalp activity — drag-to-rotate, per-band decomposition — spectrogram, band-power views                                                                                                                                | Implemented prototype               |
| PRO Mobile      | Mobile/tablet companion: installable zero-install PWA — live metrics, literature indices, band power, events, marker drops, session control — LAN-direct or anywhere via the hub relay, URL-token pairing, no app store, no account                   | Implemented local-first alternative |
| Emotiv Cloud    | Content-hashed local session archive plus self-hosted team hub (Docker): member tokens, shared lab archive, admin console; file replication through Syncthing/Dropbox/iCloud                                                                          | Implemented local-first alternative |
| API             | Localhost JSON API for status, metrics, events, session control, and external markers                                                                                                                                                                 | Implemented                         |
| BCI-OSC         | Pure-Python OSC UDP output for metrics and command events                                                                                                                                                                                             | Implemented                         |
| LSL             | LSL input plus optional EEG and metric outlets                                                                                                                                                                                                        | Implemented; optional `pylsl` extra |

The honest distinction: Emotiv Companion provides an inspectable research and
interoperability foundation, not a managed commercial service, proprietary cloud
model, warranty, or medical device.

## Emotiv Companion vs Emotiv One

Feature comparison against the commercial
[Emotiv One](https://www.emotiv.com/emotiv-one) subscription (accessed December
2026; Emotiv One is priced per headset, billed yearly, and EmotivIQ/model/API
analysis is metered in tokens):

| Area                   | Emotiv One                                                                                                                                                                                                                                                                                         | Emotiv Companion                                                                                                                                                                                                                                                                                                                                |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cost                   | $49–$89/month per headset billed yearly ($588–$1,068/yr by plan and headset); renews automatically; non-refundable; headset hardware $399–$2,899 extra                                                                                                                                             | Free — MIT license, no account, no subscription, no hardware requirement (bundled real-data replay works with no headset at all)                                                                                                                                                                                                                |
| License                | Proprietary EULA; closed source                                                                                                                                                                                                                                                                    | MIT open source — inspect, fork, and modify every layer                                                                                                                                                                                                                                                                                         |
| Multi-headset          | Simultaneous synchronized multi-headset recording in EmotivPRO                                                                                                                                                                                                                                     | Synchronized multi-source acquisition core — sample-aligned merging, NaN-dropout accounting, per-headset decomposition — validated; full per-headset metrics pipeline integration in progress. Honest partial                                                                                                                                   |
| Metering               | EmotivIQ analysis, models, and API calls metered in tokens; recording, storage, and viewing unmetered                                                                                                                                                                                              | Nothing is metered — local computation has no marginal cost                                                                                                                                                                                                                                                                                     |
| Recording and export   | EmotivPRO raw EEG recording, viewing, and export                                                                                                                                                                                                                                                   | Live Cortex recording, replay, markers, annotations, motion (IMU) capture, quality monitoring, CSV/NPZ/EDF/BIDS-like export — unmetered                                                                                                                                                                                                         |
| Experiments            | Emotiv Studio visual experiment builder with media stimuli — but Studio activates only with EmotivIQ consent to cloud brain-data processing                                                                                                                                                        | In-app visual experiment builder, versioned local JSON protocols, time-locked media stimuli, counterbalanced/randomized ordering, CPT/n-back/oddball tasks, sham arms, participant registry — fully offline, no consent gates                                                                                                                   |
| Analysis               | Per-stimulus response analysis, creative A/B testing, post-session annotation, processing pipelines — in the cloud                                                                                                                                                                                 | Per-stimulus response profiles, A/B variant comparison with Cohen's d, epoching/ERP with artifact rejection, post-session annotations, batch pipeline with self-contained HTML reports, Welch PSD explorer with individual alpha peak, power-weighted coherence, longitudinal cross-session learning trends with cohort aggregation — all local |
| AI insights            | EmotivIQ proprietary cloud models trained partly on consented user data                                                                                                                                                                                                                            | Peer-reviewed literature indices (engagement/workload/fatigue/approach-withdrawal/arousal) with citations and real-data validation benchmarks, plus transparent composites — but not vendor-validated                                                                                                                                           |
| Mental commands        | Trained performance detections — mental commands and facial expressions refined over years of proprietary data                                                                                                                                                                                     | Not implemented — no trained detection models. Honest gap: transparent spectral indices only                                                                                                                                                                                                                                                    |
| 3D visualization       | BrainViz real-time 3D brain activity                                                                                                                                                                                                                                                               | Interactive sensor-informed 3D scalp activity: drag-to-rotate mesh, per-band (delta–gamma) decomposition — no source-localization claims                                                                                                                                                                                                        |
| Cloud                  | Managed Emotiv Cloud storage with multi-device sync                                                                                                                                                                                                                                                | Content-hashed local archive plus a self-hosted team server (Docker, zero dependencies): member tokens with per-member attribution, shared lab archive, admin console, live-session relay for anywhere companion access — Syncthing/Dropbox for file sync, hub for collaboration                                                                |
| API                    | Cloud API, metered in tokens                                                                                                                                                                                                                                                                       | Loopback JSON API for status, metrics, events, session control, annotations, and markers — unlimited                                                                                                                                                                                                                                            |
| BCI-OSC                | Included                                                                                                                                                                                                                                                                                           | Pure-Python OSC UDP output for metrics and command events                                                                                                                                                                                                                                                                                       |
| LSL                    | Included                                                                                                                                                                                                                                                                                           | LSL input plus optional EEG and metric outlets (`pylsl` extra)                                                                                                                                                                                                                                                                                  |
| Mobile                 | PRO Mobile/Tablet apps, cloud-account pairing                                                                                                                                                                                                                                                      | Zero-install web companion, installable as a PWA: live metrics/indices/band power/events, marker drops, session start/stop — served by the desktop over the LAN, or reachable from anywhere through the self-hosted hub relay; URL-token pairing, no app store, no account                                                                      |
| Consent dependency     | Studio and EmotivIQ features inside EmotivPRO activate only with consent to cloud brain-data processing and model training; withdrawal is forward-only — data already used to train models stays part of them. Private plans drop the consent requirement by dropping Studio and EmotivIQ entirely | Every feature works with zero consent gates — there is nothing to opt out of because nothing leaves the machine                                                                                                                                                                                                                                 |
| Offline use            | Recording and local storage work offline; experiments, insights, sync, and the API need the cloud                                                                                                                                                                                                  | Fully offline — every feature, including analysis and reports, works with no network at all                                                                                                                                                                                                                                                     |
| Data privacy           | With consent, brain data trains Emotiv's proprietary models under a non-identifying reference; 'we license models, never your data'                                                                                                                                                                | Neural data never leaves the machine by default; no telemetry, no training on user data                                                                                                                                                                                                                                                         |
| Ecosystem              | Brainwear consumer app, Emotiv Play games, neuromarketing solutions, enterprise/OEM partnerships                                                                                                                                                                                                   | None — a research workstation, not a consumer ecosystem. Honest gap                                                                                                                                                                                                                                                                             |
| Validation and support | Vendor-validated proprietary models, early model access on research headsets, commercial support, admin console, lab pooling and volume licensing                                                                                                                                                  | Community software without warranty — but every index carries its citation, plaintext method, and a validation benchmark you can execute against real data yourself                                                                                                                                                                             |
| Hardware               | Emotiv headsets only: EPOC X/X PRO, Flex 2, Insight, MN8 — $399–$2,899                                                                                                                                                                                                                             | Emotiv headsets through Cortex, any LSL EEG source, plus bundled hardware-free replay of real Emotiv EPOC recordings                                                                                                                                                                                                                            |

Where Emotiv One genuinely leads: vendor-validated proprietary models, trained
mental-command and facial-expression detections refined over years of data,
managed cloud sync, commercial support, and a consumer ecosystem (Brainwear,
Emotiv Play). Where Emotiv Companion leads: every feature works offline with
zero consent gates, nothing is metered, the analysis layer is inspectable down
to the formula, and several measurements — power-weighted coherence, individual
alpha peak tracking, longitudinal learning trends — have no Emotiv One
counterpart at all. The deepest structural difference: in Emotiv One,
experiments and insights are contingent on consenting to cloud brain-data
processing, and withdrawal is forward-only; in Emotiv Companion there is nothing
to withdraw from because nothing ever leaves.

## Desktop quick start

```bash
cd packages/apps/cross/qt
uv sync --group dev
uv run open-emotiv
```

The application opens in hardware-free replay mode using bundled 14-channel
Emotiv EPOC recordings from the CC-BY STEW dataset. Replay validates the full
software path but is **not contingent neurofeedback**. Connect live hardware
from Settings after starting EMOTIV Launcher and exporting:

```bash
export EMOTIV_CLIENT_ID=...
export EMOTIV_CLIENT_SECRET=...
```

Install optional Lab Streaming Layer support with:

```bash
uv sync --group dev --extra lsl
```

## Open integrations

### Local JSON API

Enable from **Settings → Open integrations**, programmatically through the
session controller, or at launch with `open-emotiv --api` (optionally
`--api PORT`). Default bind is loopback-only `127.0.0.1:8765`.

- `GET /health`
- `GET /v1/status`
- `GET /v1/metrics/latest`
- `GET /v1/events?limit=100`
- `POST /v1/markers`
- `POST /v1/session/start`
- `POST /v1/session/stop`

Mutating endpoints are queued onto the GUI thread rather than executed in the
HTTP worker.

### OSC

Enable from Settings, `open-emotiv --osc`, or environment variables:

```bash
export OPENEMOTIV_OSC=1
export OPENEMOTIV_OSC_HOST=127.0.0.1
export OPENEMOTIV_OSC_PORT=57120
```

Messages are emitted under `/openemotiv/metrics/*` and
`/openemotiv/mental-command` for OSC-compatible tools such as Max/MSP,
TouchDesigner, Resolume, Ableton Live, and python-osc clients.

### LSL

With `--extra lsl`, enable EEG and metric outlets from Settings or launch with
`open-emotiv --lsl-outlets`. The existing input abstraction can also consume
external `type=EEG` streams.

### Batch reports

Process one export or a folder of sessions locally — artifact scan, spectral
summary, ERP analysis, insights, and figures — and generate a self-contained
HTML report without uploading anything:

```bash
open-emotiv-report ~/Documents/open-emotiv/neurofeedback-experiment-*.json
```

### User-controlled cloud

**Analysis → Publish** copies the latest export into a portable content-hashed
archive under `~/Documents/open-emotiv/cloud`. Place or replicate that folder
through any user-controlled backend. Emotiv Companion never uploads neural data
to a service of its own.

## Data, privacy, and scientific use

- Recording, analysis, export, API, OSC, and local cloud storage work without a
  cloud account.
- Participant identifiers are pseudonymous local labels; do not enter direct
  personal identifiers.
- Local insights are explainable heuristics computed from exported spectral
  features. They are not medical, diagnostic, or proprietary validated metrics.
- Sensor-informed scalp visualizations are topographic illustrations, not
  inverse source localization.

## License

MIT. See [LICENSE](LICENSE).
