from pathlib import Path

from sweep.models import Risk, Rule


def match(path: Path, siblings: frozenset[str]) -> Rule | None:
    if path.name == "target" and "Cargo.toml" in siblings:
        return Rule(
            "Rust build output", Risk.SAFE, "target beside Cargo.toml; Cargo can rebuild it."
        )
    return None
