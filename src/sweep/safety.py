"""Conservative metadata-only boundaries; these are not deletion authorizations."""

from pathlib import Path

from sweep.models import Risk, Rule

PERSONAL = {"Desktop", "Documents", "Downloads", "Movies", "Music", "Pictures"}
PRIVATE_NAMES = {".git", ".ssh", ".gnupg", ".aws", ".kube", ".private"}
PRIVATE_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".pem", ".key", ".keychain-db"}
PRIVATE_HOME_PATHS = (
    "Library/Messages",
    "Library/Mail",
    "Library/Keychains",
    "Library/Mobile Documents",
    "Library/CloudStorage",
    "Library/Application Support/MobileSync",
)


def protection(path: Path, home: Path) -> Rule | None:
    """Apply ancestor-aware protection even for explicitly selected subpaths."""
    if any(part in PRIVATE_NAMES for part in path.parts):
        return Rule("Private data", Risk.PROTECTED, "Repository metadata or private state.")
    roots = [home / name for name in PERSONAL | {".Trash"}]
    roots.extend(home / name for name in PRIVATE_HOME_PATHS)
    if any(path.is_relative_to(root) for root in roots):
        return Rule(
            "Personal data", Risk.PROTECTED, "Personal or cloud data; contents not scanned."
        )
    if sensitive_file(path):
        return Rule("Sensitive file", Risk.PROTECTED, "Database or possible credentials.")
    return None


def sensitive_file(path: Path) -> bool:
    if path.suffix.lower() in PRIVATE_SUFFIXES:
        return True
    return any(part == ".env" or part.startswith(".env.") for part in path.parts)
