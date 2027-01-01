# Contributing to Emotiv Companion

Thanks for contributing to Emotiv Companion — a real-time EEG neurofeedback and
visualization prototype for attention and flow regulation, built as an Emotiv
NeuroDiscovery Grant project.

## Repository layout

- `packages/apps/cross/qt` — PySide6/QtQuick desktop app. EEG acquisition
  (`core/stream.py`), band-power metrics (`core/metrics.py`), and the QML UI are
  kept strictly separate; the acquisition layer is isolated so a Cortex or LSL
  source can replace the simulator.
- `packages/landing` — Next.js static-export site (project proposal + blog)
  deployed to GitHub Pages at
  `https://hieudoanm.github.io/companion.emotiv.com/`.
- `packages/landing/blog/` — Markdown posts rendered by the `/blog` routes.
- `assets/` — branding masters.
- `docs/` — project documentation.
- `scripts/` — helper scripts.

## Ground rules

- No scientific logic in QML — controllers consume `core.stream` and
  `core.metrics`; keep signal processing in Python.
- Long-running acquisition or export work must not block the GUI thread.
- The landing is a static export: no API routes or server runtime.
- Blog posts are plain Markdown in `packages/landing/blog/` with optional
  `title`/`date`/`description` frontmatter.

## Development

```bash
# Desktop app (Python, uv)
cd packages/apps/cross/qt
uv sync --group dev
uv run pytest
uv run ruff check .
uv run open-emotiv

# Landing (pnpm workspace + turbo, from repo root)
pnpm install
pnpm --filter @companion.emotiv.com/landing dev
pnpm lint && pnpm typecheck && pnpm test && pnpm build
```

Or use the root shortcuts: `make help`.

## Git hooks

Husky + lint-staged run Prettier on staged web files; commitlint enforces
Conventional Commits (`feat:`, `fix:`, `docs:`, …).

## Validation

- `cd packages/apps/cross/qt && uv run pytest && uv run ruff check .`
- `cd packages/landing && pnpm lint && pnpm typecheck && pnpm build`
- `make ci` runs everything above from the root.
