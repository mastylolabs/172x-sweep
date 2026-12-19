from pathlib import Path

from sweep.models import Risk, Rule

CACHES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".tox", ".nox"}


def match(path: Path, siblings: frozenset[str]) -> Rule | None:
    del siblings
    if path.name in CACHES:
        return Rule("Python artifacts", Risk.SAFE, "Recognized generated Python cache/environment.")
    if path.name in {".venv", "venv", "env"}:
        return Rule(
            "Python virtual environment",
            Risk.REVIEW,
            "Conventional environment directory; dependencies or local changes may be unique.",
        )
    return None


def locations(home: Path) -> dict[Path, Rule]:
    rule = Rule("Python package cache", Risk.SAFE, "Download/build cache; use its package manager.")
    return {home / p: rule for p in (".cache/uv", ".cache/pip", "Library/Caches/pip")}
