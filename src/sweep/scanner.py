"""Read-only discovery orchestration with explicit home and path scopes."""

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from sweep.measurement import measure
from sweep.models import Candidate, Disk, Risk, Rule, ScanIssue, ScanReport
from sweep.safety import protection
from sweep.scanners import colima, docker, homebrew, macos, node, python, rust, xcode
from sweep.scanners.filesystem import Entry, open_directory, walk


def known_locations(home: Path) -> dict[Path, Rule]:
    result: dict[Path, Rule] = {}
    for scanner in (python, node, xcode, docker, colima, homebrew, macos):
        result.update(scanner.locations(home))
    return result


def classify(entry: Entry, home: Path, locations: dict[Path, Rule]) -> Rule | None:
    path = entry.path
    protected = protection(path, home)
    if protected:
        return protected
    if stat.S_ISLNK(entry.metadata.st_mode):
        return Rule("Symbolic link", Risk.PROTECTED, "Link target is never followed or measured.")
    for known, known_rule in locations.items():
        if path.is_relative_to(known):
            return known_rule
    if not entry.is_directory:
        return None
    matchers: tuple[Callable[[Path, frozenset[str]], Rule | None], ...] = (
        python.match,
        node.match,
        rust.match,
    )
    for match in matchers:
        rule = match(path, entry.siblings)
        if rule:
            return rule
    if path.name in {"build", "dist"}:
        return Rule("Generic build output", Risk.REVIEW, "Name alone cannot establish ownership.")
    return macos.match_cache(path, home)


@dataclass(slots=True)
class Discovery:
    home: Path
    root: Path
    locations: dict[Path, Rule]
    candidates: list[Candidate] = field(default_factory=list)
    issues: list[ScanIssue] = field(default_factory=list)
    seen: set[tuple[int, int]] = field(default_factory=set)

    def visit(self, entry: Entry) -> bool:
        rule = classify(entry, self.home, self.locations)
        if rule:
            self.candidates.append(measure(entry.path, rule, self.home, self.seen, self.issues))
            return False
        # Walk only recognized routes through Library, not unrelated application data.
        if self.home.is_relative_to(self.root) and entry.path.is_relative_to(self.home / "Library"):
            return self.library_route(entry.path)
        return entry.is_directory

    def library_route(self, path: Path) -> bool:
        cache = self.home / "Library/Caches"
        if path == cache or path.is_relative_to(cache):
            return True
        return any(known.is_relative_to(path) for known in self.locations)


def absolute_path(path: Path) -> Path:
    # resolve() would follow symlinks before the no-follow validation.
    return Path(os.path.abspath(path.expanduser()))  # noqa: PTH100


def scan_path(path: Path | None = None, *, home: Path | None = None) -> ScanReport:
    """Default to home; explicit paths never add locations outside that subtree."""
    user_home = absolute_path(home or Path.home())
    root = absolute_path(path or user_home)
    # Validate the root through descriptor-relative opens, including its ancestors.
    # Symlink roots are rejected instead of silently resolving a different scope.
    descriptor = open_directory(root)
    try:
        usage = os.fstatvfs(descriptor)
    finally:
        os.close(descriptor)
    discovery = Discovery(user_home, root, known_locations(user_home))
    walk(root, discovery.visit, discovery.issues)
    candidates = tuple(
        sorted(
            discovery.candidates,
            key=lambda c: (-(c.allocated_bytes or 0), str(c.path)),
        )
    )
    disk = Disk(
        root,
        usage.f_blocks * usage.f_frsize,
        (usage.f_blocks - usage.f_bfree) * usage.f_frsize,
        usage.f_bavail * usage.f_frsize,
    )
    return ScanReport(root, disk, candidates, tuple(discovery.issues))
