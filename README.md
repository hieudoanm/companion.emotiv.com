# open.emotiv

**open.emotiv** is a free and open-source, local-first EEG workstation for
Emotiv-compatible research and brain-computer-interface experimentation. It is
inspired by the major capability areas of Emotiv One — recording, experiment
execution, insights, 3D visualization, cloud synchronization, APIs, BCI-OSC, and
Lab Streaming Layer — while keeping every layer inspectable and portable.

open.emotiv is independent community software. It is not affiliated with or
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
</table>

Full contact sheets in both themes:
[`screenshots/dark`](packages/apps/cross/qt/screenshots/dark/00-contact-sheet.png)
·
[`screenshots/light`](packages/apps/cross/qt/screenshots/light/00-contact-sheet.png)
— regenerate from `packages/apps/cross/qt` with
`uv run python scripts/screenshot.py --theme dark|light`.

## Platform map

| Emotiv One area | open.emotiv implementation                                                                                                                                                                                                                            | Status                              |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| EmotivPRO       | Live Cortex raw-EEG recording, replay source, live/post-session markers and annotations, motion (IMU) capture, epoching/ERP analysis, batch HTML reports, CSV/NPZ/EDF/BIDS-like export                                                                | Implemented foundation              |
| Emotiv Studio   | Visual in-app experiment builder, versioned JSON experiment protocols, time-locked media stimulus presentation, counterbalanced randomization, per-stimulus response profiles, A/B variant comparison, CPT/n-back/oddball tasks, participant registry | Implemented foundation              |
| EmotivIQ        | Literature-derived indices with citations — engagement (Pope 1995), workload (Gevins 2003), fatigue (Jap 2009), frontal alpha asymmetry (Davidson 1998), arousal — validated against real-data contrasts, plus transparent composite heuristics       | Implemented, not vendor-validated   |
| BrainViz        | Interactive sensor-informed 3D scalp activity — drag-to-rotate, per-band decomposition — spectrogram, band-power views                                                                                                                                | Implemented prototype               |
| PRO Mobile      | Mobile/tablet companion: zero-install web session viewer served over the LAN — live metrics, literature indices, band power, events, marker drops — paired by URL token, no app store, no account                                                     | Implemented local-first alternative |
| Emotiv Cloud    | Content-hashed local session archive; replicate through Syncthing/Dropbox/iCloud/lab storage                                                                                                                                                          | Implemented local-first alternative |
| API             | Localhost JSON API for status, metrics, events, session control, and external markers                                                                                                                                                                 | Implemented                         |
| BCI-OSC         | Pure-Python OSC UDP output for metrics and command events                                                                                                                                                                                             | Implemented                         |
| LSL             | LSL input plus optional EEG and metric outlets                                                                                                                                                                                                        | Implemented; optional `pylsl` extra |

The honest distinction: open.emotiv provides an inspectable research and
interoperability foundation, not a managed commercial service, proprietary cloud
model, warranty, or medical device.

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
through any user-controlled backend. OpenEmotiv never uploads neural data to a
service of its own.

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
