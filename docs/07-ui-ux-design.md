# 07 — UI/UX design

## Desktop app (QML)

Layout is a single window (`qml/Main.qml`) composed of:

- **Sidebar** — session controls (start/stop/reset), status, metric cards.
- **EegCanvas** — scrolling multi-channel traces; the visual anchor.
- **LineChart** ×2 — attention and flow history.
- **BandBars** — relative power per band.
- **BrainPanel** — cortical activation image via `image://brain`.
- **Panel / MetricCard / ActionButton** — shared primitives.

Design rules:

- **Legible at a glance, calm over time.** Traces use the theme's content
  color at moderate alpha; indices are large numerals, not gauges.
- **No decoration that competes with signal.** Panels are flat surfaces;
  emphasis comes from the data.
- **Honest states.** `status` strings ("connecting…", "stream error") are
  first-class UI; a stalled stream shows staleness rather than frozen
  plausible numbers.
- **Controller-thin QML.** All logic lives in `SessionController`; QML
  binds properties and calls slots — no science in `.qml` files.

## Landing page

Stack: Next.js 16 static export, Tailwind CSS v4, daisyUI 5, Inter via
`next/font`, `react-icons/pi` (Phosphor) icons only.

Design language (shared with open.pad/open.csv family):

- **Monochrome.** Both themes are pure grayscale (`oklch` chroma 0):
  `emotive-eeg-dark` (default, white-on-black) and `emotive-eeg-light`
  (black-on-white). `primary` is the extreme neutral — buttons are
  black-on-white / white-on-black.
- **Fully rounded controls.** `--radius-field: 100rem`,
  `--radius-selector: 100rem`; boxes stay `0.75rem`.
- **Flat.** `--depth: 0`, `--noise: 0` — borders instead of shadows.
- **No `btn-outline`** — `btn-primary` for the main action,
  `btn-neutral`/`btn-ghost` for secondary.
- Theme persists in `localStorage` (`emotive-eeg-theme`) via an inline
  pre-paint script in `layout.tsx`; toggle is a stateless icon swap.

### Blog

`/blog` index cards + `/blog/[slug]` posts use the typography plugin; all
`--tw-prose-*` vars map to daisyUI theme tokens so posts follow the theme
automatically. Markdown source lives in `packages/landing/blog/`.
