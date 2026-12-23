.PHONY: dev test lint format run bench data

dev:
	uv sync --group dev

run:
	uv run emotive-eeg-desktop

test:
	uv run pytest --cov=emotive_eeg_desktop --cov-report=term-missing --cov-fail-under=80

bench:
	uv run python scripts/run_benchmarks.py

data:
	uv run python scripts/prepare_stew_data.py --subject 12

bundle:
	uv run pyinstaller emotive-eeg-desktop.spec --clean --noconfirm

lint:
	uv run ruff check .

format:
	uv run ruff format .
