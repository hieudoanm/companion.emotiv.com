# open.emotiv

**open.emotiv** is a free and open-source, local-first EEG workstation for
Emotiv-compatible research and brain-computer-interface experimentation. It is
inspired by the major capability areas of Emotiv One — recording, experiment
execution, insights, 3D visualization, cloud synchronization, APIs, BCI-OSC, and
Lab Streaming Layer — while keeping every layer inspectable and portable.

open.emotiv is independent community software. It is not affiliated with or
endorsed by Emotiv, does not include proprietary Emotiv models, and does not
make clinical or vendor-validated performance-metric claims.

## Platform map

| Emotiv One area | open.emotiv implementation                                                                                                  | Status                              |
| --------------- | --------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| EmotivPRO       | Live Cortex raw-EEG recording, replay source, markers, real-time traces, quality monitoring, CSV/NPZ/EDF/BIDS-like export   | Implemented foundation              |
| Emotiv Studio   | Versioned JSON experiment protocols, CPT/n-back/oddball tasks, sham conditions, participant registry, statistical review    | Implemented foundation              |
| EmotivIQ        | Transparent local attention/engagement/stress/relaxation/interest/excitement heuristics with method and confidence exported | Implemented, not vendor-validated   |
| BrainViz        | Real-time sensor-informed 3D scalp activity, spectrogram, band-power views                                                  | Implemented prototype               |
| Emotiv Cloud    | Content-hashed local session archive; replicate through Syncthing/Dropbox/iCloud/lab storage                                | Implemented local-first alternative |
| API             | Localhost JSON API for status, metrics, events, session control, and external markers                                       | Implemented                         |
| BCI-OSC         | Pure-Python OSC UDP output for metrics and command events                                                                   | Implemented                         |
| LSL             | LSL input plus optional EEG and metric outlets                                                                              | Implemented; optional `pylsl` extra |

The honest distinction: open.emotiv provides an inspectable research and
interoperability foundation, not a managed commercial service, proprietary cloud
model, warranty, or medical device.

## Repository layout

- `packages/apps/cross/qt` — PySide6/QML desktop workstation and scientific
  Python core.
- `packages/landing` — static Next.js product site and blog.
- `experiments/` inside the Qt package — ready-made JSON experiment designs.
- `docs/` — architecture, requirements, API, operations, and research notes.
- `assets/` — monochrome brand pipeline.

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

### User-controlled cloud

**Analysis → Publish** copies the latest export into a portable content-hashed
archive under `~/Documents/open-emotiv/cloud`. Place or replicate that folder
through any user-controlled backend. OpenEmotiv never uploads neural data to a
service of its own.

## Validation

```bash
cd packages/apps/cross/qt
uv run pytest
uv run ruff check .
uv run python scripts/run_benchmarks.py

cd ../../landing
pnpm lint && pnpm typecheck && pnpm test && pnpm build
```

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
