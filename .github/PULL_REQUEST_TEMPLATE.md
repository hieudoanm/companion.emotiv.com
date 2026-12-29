## What & why

<!-- Scientific or user-facing motivation. Link issues. -->

## Validation

<!-- Check what you ran. CI enforces all of these, but local runs iterate faster. -->

- [ ] `cd packages/apps/cross/qt && uv run pytest` — unit + integration + e2e
- [ ] `cd packages/apps/cross/qt && uv run ruff check .`
- [ ] `uv run python scripts/run_benchmarks.py` — required when touching
      acquisition, metrics, feedback, or export
- [ ] `pnpm lint && pnpm typecheck && pnpm build` — required when touching
      `packages/landing`

## Notes for reviewers

<!-- Measurement caveats, non-contingent vs contingent feedback implications, schema changes to experiment designs or exports. -->
