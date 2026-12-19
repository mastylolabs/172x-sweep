from pathlib import Path

from sweep.models import Risk, Rule
from sweep.safety import PRIVATE_HOME_PATHS


def locations(home: Path) -> dict[Path, Rule]:
    rule = Rule("Personal data", Risk.PROTECTED, "Personal or cloud data; contents not scanned.")
    return {home / p: rule for p in PRIVATE_HOME_PATHS}


def match_cache(path: Path, home: Path) -> Rule | None:
    if path.parent == home / "Library/Caches":
        return Rule("macOS application cache", Risk.REVIEW, "Unknown application cache ownership.")
    return None
