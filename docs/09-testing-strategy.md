# 09 — Testing strategy

## Desktop (`packages/apps/cross/qt`)

```bash
cd packages/apps/cross/qt
uv run pytest          # headless unit/integration tests
uv run ruff check .
uv run python scripts/run_benchmarks.py
uv run ruff format --check .
```

- **`tests/conftest.py`** sets `QT_QPA_PLATFORM=offscreen` before any Qt import
  — tests never need a display (CI-safe on `ubuntu-latest`).
- **`test_stream.py`** — `RingBuffer` append/window semantics, synthetic source
  shape/dtype/determinism (seeded), empty-chunk handling.
- **`test_metrics.py`** — `band_power_matrix` on synthetic windows: band ranges,
  relative-power normalization, short-window zeroing, and index sanity
  (relaxation high on alpha-dominant input, attention high on beta-dominant
  input).
- **`test_app.py`** — controller/session smoke tests under offscreen Qt.
- **`test_replay.py`** — bundled STEW recording contract, condition switching,
  causal filtering, and robust artifact clipping.
- **`test_experiment.py`** — phase-machine order/duration and the reproducible
  validation benchmark suite.
- **`test_session_experiment.py`** — baseline transitions, real-data source
  switching, and JSON/NPZ export integrity.

Rules:

- Metrics tests feed **constructed windows** (sine mixtures at known
  frequencies) — no randomness, no Qt.
- No inline `#[test]`-style shortcuts; tests live in `tests/` only.
- GUI-thread work stays untested by design — the seam is the pure
  `compute_metrics` function.

## Landing (`packages/landing`)

```bash
pnpm --filter @companion.emotiv.com/landing lint
pnpm --filter @companion.emotiv.com/landing typecheck
pnpm --filter @companion.emotiv.com/landing test     # vitest
pnpm --filter @companion.emotiv.com/landing build    # static export → out/
```

- vitest covers `src/lib/posts.ts` (frontmatter parsing, slug/reading-time
  derivation, stub skipping) and other pure helpers.
- `pnpm build` is the integration gate: all routes must prerender, including
  every `/blog/[slug]`.

## Repo-level

- `make ci` runs the full local gate (turbo lint/typecheck/test/build + ruff +
  pytest + validation benchmarks).
- Git hooks: lint-staged (prettier) on commit, commitlint on commit-msg.
- CI workflow mirrors `make ci` plus the GitHub Pages deploy on master.
