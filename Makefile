.PHONY: ci
ci:
	uv run ruff check .
	uv run ruff format --check .
	uv run pytest
