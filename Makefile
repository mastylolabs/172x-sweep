.PHONY: install sync format format-check lint type test complexity gate build scan todo

install sync:
	uv sync --dev

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

lint:
	uv run ruff check .

type:
	uv run mypy .

test:
	uv run pytest

complexity:
	uv run radon cc src tests -s -a

gate:
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) type
	$(MAKE) test
	$(MAKE) complexity

build:
	uv build

scan:
	PYTHONDONTWRITEBYTECODE=1 uv run --no-sync sweep scan $(ARGS)

todo:
	@cat TODO.md
