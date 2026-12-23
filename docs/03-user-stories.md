# 03 — User stories

## Researcher (EEG / BCI)

> "I want to record real work sessions with a wearable headset and get
> interpretable attention/flow numbers I can correlate with experience
> sampling — without writing a signal-processing pipeline first."

- AC-1: Launch `emotive-eeg-desktop`, select an LSL EEG stream, and see live
  traces within seconds.
- AC-2: Export or log session metrics (attention/flow history) for offline
  correlation — data leaves the app as plain numbers.
- AC-3: Read `docs/13-research-appendix.md` to audit exactly how each index
  is computed before citing it.

## Quantified-self user

> "I want a calm always-on display of my focus during the workday — a
> neurofeedback dashboard, not a medical device."

- AC-1: Start a session, glance at four index cards + trends, stop.
- AC-2: The UI never implies clinical meaning; indices are labeled as
  estimates.
- AC-3: Runs for an hour without UI degradation or thermal runaway.

## Grant reviewer / collaborator

> "I want to verify the claim that the pipeline works end-to-end before
> hardware arrives — and reproduce it on my machine."

- AC-1: `./scripts/install-local.sh --dev` runs the app on synthetic data
  with zero EEG hardware.
- AC-2: `uv run pytest` passes headless (`QT_QPA_PLATFORM=offscreen`).
- AC-3: The acquisition seam is one file (`core/stream.py`); swapping in
  Cortex/LSL touches nothing else.

## Maintainer

> "I want changes to metrics to be testable without a display or headset."

- AC-1: `compute_metrics(window, fs)` is pure NumPy — tests feed synthetic
  windows and assert index behavior.
- AC-2: New stream backends implement the same `read() -> np.ndarray`
  contract; `RingBuffer` normalizes chunk shapes.
- AC-3: `ruff check` + `pytest` gate every change via `make ci` / CI.
