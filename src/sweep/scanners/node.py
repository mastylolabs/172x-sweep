from pathlib import Path

from sweep.models import Risk, Rule


def match(path: Path, siblings: frozenset[str]) -> Rule | None:
    if path.name == "node_modules":
        risk = Risk.SAFE if "package.json" in siblings else Risk.REVIEW
        return Rule("Node dependencies", risk, "Installed packages; local edits may exist.")
    if path.name in {".next", ".nuxt", ".turbo", ".parcel-cache", ".vite"}:
        return Rule(
            "Node build cache", Risk.SAFE, "Recognized generated Node build/cache directory."
        )
    if path.name == ".pnpm-store":
        return Rule("Node package cache", Risk.SAFE, "pnpm package store; may share hard links.")
    return None


def locations(home: Path) -> dict[Path, Rule]:
    rule = Rule("Node package cache", Risk.SAFE, "Package cache; use its owning package manager.")
    return {
        home / p: rule
        for p in (
            ".npm/_cacache",
            ".npm/_npx",
            ".cache/yarn",
            ".local/share/pnpm/store",
            "Library/Caches/Yarn",
            "Library/Caches/pnpm",
            "Library/pnpm/store",
        )
    }
