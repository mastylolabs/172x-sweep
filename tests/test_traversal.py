import os
from pathlib import Path

import pytest

from sweep.models import ScanIssue
from sweep.scanner import scan_path
from sweep.scanners import filesystem
from tests.conftest import artifact


def test_directory_replaced_with_symlink_does_not_escape(
    home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache = home / "__pycache__"
    nested = artifact(cache / "nested")
    outside = artifact(tmp_path / "outside", payload=b"private" * 1000)
    original = filesystem._descend

    def raced(
        parent: int,
        entry: filesystem.Entry,
        visit: filesystem.Visitor,
        issues: list[ScanIssue],
        depth: int,
    ) -> None:
        if entry.path == nested:
            nested.rename(home / "relocated")
            nested.symlink_to(outside)
        original(parent, entry, visit, issues, depth)

    monkeypatch.setattr(filesystem, "_descend", raced)
    result = scan_path(cache, home=home)
    assert not result.complete
    assert result.candidates[0].apparent_bytes == 0
    assert not result.candidates[0].complete


def test_disappearing_file_produces_partial_result(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = artifact(home / "__pycache__")
    original = filesystem.list_names

    def vanished(fd: int, path: Path, issues: list[ScanIssue]) -> frozenset[str]:
        names = original(fd, path, issues)
        if path == cache:
            (cache / "payload").unlink()
        return names

    monkeypatch.setattr(filesystem, "list_names", vanished)
    result = scan_path(home, home=home)
    assert not result.complete
    assert result.issues[0].path == cache / "payload"


def test_filesystem_boundary_is_skipped(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mounted = artifact(home / "mounted/__pycache__")
    original = filesystem._visit_at

    def other_device(
        parent: int,
        path: Path,
        siblings: frozenset[str],
        visit: filesystem.Visitor,
        issues: list[ScanIssue],
        device: int | None,
        depth: int,
    ) -> None:
        if path == mounted.parent and device is not None:
            device += 1
        original(parent, path, siblings, visit, issues, device, depth)

    monkeypatch.setattr(filesystem, "_visit_at", other_device)
    result = scan_path(home, home=home)
    assert not result.candidates
    assert result.issues[0].reason == "Other filesystem skipped"


def test_scandir_error_is_captured(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(_descriptor: int) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(os, "scandir", denied)
    result = scan_path(home, home=home)
    assert not result.complete
    assert all(issue.reason == "Permission denied" for issue in result.issues)
