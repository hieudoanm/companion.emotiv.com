# AGENTS.md — companion.emotiv.com

Open-source local-first EEG workstation for recording, experiments, 3D
visualization, transparent insights, portable storage, and API/OSC/LSL
interoperability with Emotiv-compatible hardware.

## Structure

- `packages/apps/cross/qt` — PySide6 + QtQuick/QML desktop application
  (uv-managed Python project).
- `packages/landing` — Next.js static-export landing site + `/blog` (Markdown
  posts in `packages/landing/blog/`).
- `packages/server` — self-hosted team server (Docker): member-token auth,
  shared lab session archive, admin console; zero dependencies.
- `assets/` — branding pipeline: canonical SVGs → PNG/ICO →
  `packages/landing/public/`.
- `docs/` — numbered design series (00–13), indexed by `docs/README.md`.
- `scripts/` — `install.sh` (curl installer) / `install-local.sh` (uv tool
  install / source run).

## Commands

```bash
pnpm install          # JS workspace deps (also installs husky hooks)
pnpm dev              # turbo dev — landing on :3000
pnpm lint && pnpm typecheck && pnpm test && pnpm build   # turbo, all packages
make help             # shortcuts: desktop, test-qt, lint-qt, landing, ci, clean

cd packages/apps/cross/qt
uv sync --group dev
uv run pytest
uv run ruff check .
uv run python scripts/run_benchmarks.py
uv run open-emotiv
```

## Conventions

- pnpm workspace + Turborepo; JS packages scoped `@open-emotiv/*`.
- The landing is a static export (`output: "export"`); `basePath`/`assetPrefix`
  are `/companion.emotiv.com` in production. No API routes or server runtime.
- Blog posts are Markdown in `packages/landing/blog/` with optional
  `title`/`date`/`description` frontmatter; files under 50 words are skipped.
- Keep EEG acquisition, signal processing, visualization, and Qt UI separate.
- UI/controllers should consume `core.stream` and `core.metrics`; scientific
  logic must not live in QML.
- Long-running acquisition or export work must not block the GUI thread.
- Conventional Commits (commitlint); husky + lint-staged on commit.
- Renovate pinned ranges (`renovate.json`).

## Validation

```bash
cd packages/apps/cross/qt && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run python scripts/run_benchmarks.py
cd packages/landing && pnpm lint && pnpm typecheck && pnpm build
make ci   # everything above from the root
```
