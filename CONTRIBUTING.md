# Contributing to 172X Sweep

Thank you for contributing to 172X Sweep.

## Core Design Invariants

Every change must preserve the read-only safety model:

1. **Strictly read-only in V1:** No deletion, cleanup, pruning, service control, subprocess
   execution, or network calls.
2. **Metadata only:** Never read user file contents; never enumerate protected directories; never
   follow symbolic links during discovery or measurement.
3. **Conservative classification:** When uncertain, prefer `REVIEW` or `PROTECTED` over `SAFE`.
   A candidate containing protected descendants must be promoted to `PROTECTED`.
4. **Minimal dependencies:** Keep runtime dependencies lean (`typer`, `rich`, and the Python
   standard library).
5. **Typed, small, verifiable code:** Python 3.12+, strict `mypy`, Ruff clean, and Radon complexity
   `A` or `B`.

## Development Setup

```sh
git clone https://github.com/mastylolabs/172x-sweep.git
cd 172x-sweep
uv sync --dev
make gate
```

`make gate` runs:

```sh
uv run ruff format .
uv run ruff check .
uv run mypy .
uv run pytest
uv run radon cc src tests -s -a
```

## Pull Requests

1. Branch from `main` using a focused prefix (`feat/`, `fix/`, `docs/`, `test/`, `chore/`).
2. Keep changes small and test every new rule or edge case with synthetic filesystem trees (all
   tests run under the read-only audit hook).
3. Run `make gate` and `make build` before opening your PR.
4. Keep commits clean and linear; describe why the change is safe and how it was tested.

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE)
and that you will abide by the [Code of Conduct](CODE_OF_CONDUCT.md).
