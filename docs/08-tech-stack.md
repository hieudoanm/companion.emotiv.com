# 08 — Tech stack

## Desktop app — Python

| Piece       | Choice                                           | Why                                                                             |
| ----------- | ------------------------------------------------ | ------------------------------------------------------------------------------- |
| Language    | Python ≥3.11                                     | Signal-processing ecosystem and research-community lingua franca                |
| GUI         | PySide6 + QtQuick/QML                            | Mature bindings, scene-graph rendering, `QQuickImageProvider` for the brain map |
| Numerics    | NumPy                                            | FFT band power, ring buffers — no GPU needed at 128 Hz                          |
| Viz raster  | Matplotlib (Agg)                                 | Offline PNG render of scalp/cortical maps, decoupled from QML paint             |
| Acquisition | Cortex websocket client; `pylsl` optional extra  | Cortex for live Emotiv hardware; LSL is the de-facto open BCI transport         |
| API/OSC     | Python standard library                          | Loopback HTTP JSON and OSC UDP need no service or extra dependency              |
| Packaging   | hatchling + `uv`                                 | `pyproject.toml` → wheel; `uv tool install` exposes the entry point             |
| Tests       | pytest + pytest-qt (`QT_QPA_PLATFORM=offscreen`) | Headless CI-safe                                                                |
| Lint/format | ruff (`line-length=100`, `py311`)                | Fast, single tool                                                               |

## Landing — TypeScript

| Piece     | Choice                                    | Why                                                                  |
| --------- | ----------------------------------------- | -------------------------------------------------------------------- |
| Framework | Next.js 16 App Router, `output: "export"` | Static site → GitHub Pages, zero server                              |
| Styling   | Tailwind CSS v4 + daisyUI 5               | Theme tokens drive both light/dark; typography plugin for blog prose |
| Icons     | `react-icons/pi` (Phosphor)               | Matches the branding glyph (`PiBrain`)                               |
| Markdown  | `marked` (build-time only)                | Blog posts are plain `.md` files                                     |
| Tests     | vitest                                    | Unit tests for lib helpers                                           |
| Monorepo  | pnpm workspace + Turborepo                | `@open-emotiv/*` packages, cached task graph                         |
| Git hooks | husky + lint-staged + commitlint          | Prettier on staged files; Conventional Commits                       |

## Repo tooling

- `uv` for Python env/deps (`uv.lock` committed); `pnpm` for JS
  (`pnpm-lock.yaml` at root, workspace).
- CI (`.github/workflows/ci-desktop.yaml` and `ci-landing.yaml`): `desktop-qt`
  job (setup-uv → ruff + pytest) and `landing-build`/`landing-deploy`
  (typecheck/lint/vitest/ build → GitHub Pages artifact).
- Renovate (`renovate.json`, pinned ranges) keeps deps current.

## Pinned versions (as of scaffold)

PySide6 ≥6.6, NumPy ≥2.0, Matplotlib ≥3.9; Next 16.5.3, React 19.3.1, Tailwind
4.3.5, daisyUI 5.8.3, TypeScript 6.0.3, pnpm 12.30.1, Node 26.15.1.
