from pathlib import Path

from sweep.models import Risk, Rule


def locations(home: Path) -> dict[Path, Rule]:
    rule = Rule(
        "Homebrew cache", Risk.SAFE, "Cached packages/downloads; installed formulae excluded."
    )
    return {home / p: rule for p in ("Library/Caches/Homebrew", ".cache/Homebrew")}
