"""POSIX descriptor-relative traversal: no content reads and no followed symlinks."""

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from sweep.models import ScanIssue

MAX_DEPTH = 128


@dataclass(frozen=True, slots=True)
class Entry:
    path: Path
    metadata: os.stat_result
    siblings: frozenset[str]

    @property
    def is_directory(self) -> bool:
        return stat.S_ISDIR(self.metadata.st_mode)


type Visitor = Callable[[Entry], bool]


def open_directory(path: Path) -> int:
    """Pin every ancestor without following links; caller owns the returned fd."""
    descriptor = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for name in path.parts[1:]:
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
    except OSError:
        os.close(descriptor)
        raise
    return descriptor


def list_names(descriptor: int, path: Path, issues: list[ScanIssue]) -> frozenset[str]:
    try:
        with os.scandir(descriptor) as entries:
            return frozenset(entry.name for entry in entries)
    except OSError as exc:
        issues.append(ScanIssue(path, exc.strerror or "Cannot list directory"))
        return frozenset()


def walk(path: Path, visit: Visitor, issues: list[ScanIssue]) -> None:
    """Visit root and descendants, pruning whenever visit returns False."""
    try:
        parent = open_directory(path.parent)
    except OSError as exc:
        issues.append(ScanIssue(path, exc.strerror or "Cannot open parent without following links"))
        return
    try:
        names = list_names(parent, path.parent, issues)
        _visit_at(parent, path, names, visit, issues, device=None, depth=0)
    finally:
        os.close(parent)


def _visit_at(
    parent: int,
    path: Path,
    siblings: frozenset[str],
    visit: Visitor,
    issues: list[ScanIssue],
    device: int | None,
    depth: int,
) -> None:
    try:
        metadata = os.stat(path.name or ".", dir_fd=parent, follow_symlinks=False)
        if device is not None and metadata.st_dev != device:
            issues.append(ScanIssue(path, "Other filesystem skipped"))
            return
        entry = Entry(path, metadata, siblings)
        if not visit(entry) or not entry.is_directory:
            return
        _descend(parent, entry, visit, issues, depth)
    except OSError as exc:
        issues.append(ScanIssue(path, exc.strerror or "Metadata unavailable"))


def _descend(
    parent: int, entry: Entry, visit: Visitor, issues: list[ScanIssue], depth: int
) -> None:
    if depth >= MAX_DEPTH:
        issues.append(ScanIssue(entry.path, "Traversal depth limit reached"))
        return
    descriptor = os.open(
        entry.path.name or ".",
        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
        dir_fd=parent,
    )
    try:
        current = os.fstat(descriptor)
        if (current.st_dev, current.st_ino) != (entry.metadata.st_dev, entry.metadata.st_ino):
            issues.append(ScanIssue(entry.path, "Directory changed during scan"))
            return
        names = list_names(descriptor, entry.path, issues)
        for name in sorted(names):
            _visit_at(
                descriptor, entry.path / name, names, visit, issues, current.st_dev, depth + 1
            )
    finally:
        os.close(descriptor)
