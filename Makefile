# emotive.eeg — EEG neurofeedback research prototype
# Common tasks: make help

.PHONY: help install desktop test-qt lint-qt fmt-qt bench-qt landing test lint typecheck build ci clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

install: ## Install JS workspace deps (also installs husky hooks)
	pnpm install

desktop: ## Install + run the Qt desktop app (uv)
	cd packages/apps/desktop/qt && uv sync --group dev && uv run emotive-eeg-desktop

test-qt: ## Run Qt app tests
	cd packages/apps/desktop/qt && uv run pytest

lint-qt: ## Lint Qt app (ruff)
	cd packages/apps/desktop/qt && uv run ruff check .

bench-qt: ## Run real-data validation benchmarks
	cd packages/apps/desktop/qt && uv run python scripts/run_benchmarks.py

fmt-qt: ## Format Qt app (ruff)
	cd packages/apps/desktop/qt && uv run ruff format .

landing: ## Build the landing site (Next.js static export) → packages/landing/out
	pnpm --filter @emotive-eeg/landing build

test: ## Run all tests (turbo + pytest)
	pnpm test
	$(MAKE) test-qt

lint: ## Lint all JS/TS packages
	pnpm lint

typecheck: ## Typecheck all JS/TS packages
	pnpm typecheck

build: ## Build all JS/TS packages
	pnpm build

ci: ## Reproduce CI locally: lint + typecheck + test + build + ruff + pytest
	pnpm lint && pnpm typecheck && pnpm test && pnpm build
	$(MAKE) lint-qt test-qt bench-qt

clean: ## Remove build outputs
	rm -rf packages/landing/out packages/landing/.next
	find packages -type d -name __pycache__ -prune -exec rm -rf {} +
