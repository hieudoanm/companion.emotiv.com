.PHONY: dev test lint format run

dev:
	uv sync --group dev

run:
	uv run emotive-eeg-desktop

test:
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .
