import os
from pathlib import Path

import pytest

from sweep.models import Risk, ScanIssue
from sweep.scanner import scan_path
from sweep.scanners import filesystem
from tests.conftest import artifact


@pytest.mark.parametrize(
    "relative",
    [
        "Documents",
        "Pictures",
        "Movies",
        "Desktop",
        "Downloads",
        "Music",
        ".Trash",
        "Library/Messages",
        "Library/Mail",
        "Library/Keychains",
        "Library/Mobile Documents",
        "Library/CloudStorage",
        "Library/Application Support/MobileSync",
        ".ssh",
        ".gnupg",
        ".aws",
        ".kube",
        ".private",
        "repo/.git",
    ],
)
def test_protected_directories_are_not_enumerated(
    home: Path, relative: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    protected = artifact(home / relative)
    artifact(protected / "node_modules")
    original = filesystem.list_names

    def guarded(fd: int, path: Path, issues: list[ScanIssue]) -> frozenset[str]:
        assert not path.is_relative_to(protected)
        return original(fd, path, issues)

    monkeypatch.setattr(filesystem, "list_names", guarded)
    result = scan_path(home, home=home)
    candidates = [item for item in result.candidates if item.path == protected]
    assert len(candidates) == 1
    assert candidates[0].risk == Risk.PROTECTED
    assert candidates[0].allocated_bytes is None


def test_explicit_descendant_of_personal_directory_is_protected(home: Path) -> None:
    path = artifact(home / "Documents/project/node_modules")
    candidate = scan_path(path, home=home).candidates[0]
    assert candidate.risk == Risk.PROTECTED
    assert candidate.apparent_bytes is None


@pytest.mark.parametrize("name", ["app.sqlite", "app.db", ".env", ".env.production", "key.pem"])
def test_sensitive_files_are_protected(home: Path, name: str) -> None:
    path = home / name
    path.write_text("never read")
    candidate = scan_path(home, home=home).candidates[0]
    assert candidate.path == path
    assert candidate.risk == Risk.PROTECTED
    assert candidate.apparent_bytes is None


def test_protected_nested_data_overrides_safe_directory(home: Path) -> None:
    cache = artifact(home / "__pycache__")
    (cache / "unique.sqlite").write_text("personal")
    candidate = scan_path(home, home=home).candidates[0]
    assert candidate.risk == Risk.PROTECTED
    assert "Contains protected" in candidate.reason
    assert candidate.apparent_bytes == len(b"generated artifact")


def test_symlinks_and_loops_are_never_followed(home: Path, tmp_path: Path) -> None:
    outside = artifact(tmp_path / "outside/__pycache__", payload=b"x" * 1024)
    (home / "linked").symlink_to(outside, target_is_directory=True)
    (home / "loop").symlink_to(home, target_is_directory=True)
    (home / "dangling").symlink_to(home / "absent")
    result = scan_path(home, home=home)
    assert result.complete
    assert len(result.candidates) == 3
    assert all(c.risk == Risk.PROTECTED and c.allocated_bytes is None for c in result.candidates)


def test_symlink_inside_candidate_does_not_inflate_size(home: Path, tmp_path: Path) -> None:
    cache = artifact(home / "__pycache__")
    outside = artifact(tmp_path / "outside", payload=b"x" * 1024)
    (cache / "external").symlink_to(outside)
    candidate = scan_path(home, home=home).candidates[0]
    assert candidate.apparent_bytes == len(b"generated artifact")
    assert candidate.skipped_links == 1


def test_symlink_root_and_ancestor_are_rejected(home: Path, tmp_path: Path) -> None:
    target = artifact(tmp_path / "outside/real")
    (home / "link").symlink_to(target.parent, target_is_directory=True)
    for root in (home / "link", home / "link/real"):
        with pytest.raises(OSError):
            scan_path(root, home=home)


def test_hard_links_are_attributed_once_across_candidates(home: Path) -> None:
    first = artifact(home / "a/__pycache__")
    second = home / "b/__pycache__"
    second.mkdir(parents=True)
    os.link(first / "payload", second / "linked")
    result = scan_path(home, home=home)
    assert sum(c.apparent_bytes or 0 for c in result.candidates) == len(b"generated artifact")
    assert sum(c.shared_files for c in result.candidates) == 1


def test_sparse_file_uses_allocated_not_logical_size(home: Path) -> None:
    cache = home / "dist"
    cache.mkdir()
    with (cache / "disk.raw").open("wb") as stream:
        stream.seek(32 * 1024 * 1024)
        stream.write(b"x")
    candidate = scan_path(home, home=home).candidates[0]
    assert candidate.apparent_bytes == 32 * 1024 * 1024 + 1
    expected = sum(p.lstat().st_blocks * 512 for p in (cache, cache / "disk.raw"))
    assert candidate.allocated_bytes == expected
    assert candidate.allocated_bytes < candidate.apparent_bytes


def test_permission_error_is_reported_and_downgrades_safe_candidate(
    home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache = artifact(home / "__pycache__")
    original = filesystem.list_names

    def denied(fd: int, path: Path, issues: list[ScanIssue]) -> frozenset[str]:
        if path == cache:
            issues.append(ScanIssue(path, "Permission denied"))
            return frozenset()
        return original(fd, path, issues)

    monkeypatch.setattr(filesystem, "list_names", denied)
    result = scan_path(home, home=home)
    assert not result.complete
    assert not result.candidates[0].complete
    assert result.candidates[0].risk == Risk.REVIEW
    assert result.candidates[0].apparent_bytes == 0


def test_depth_limit_is_explicit(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    artifact(home / "project/nested/__pycache__")
    monkeypatch.setattr(filesystem, "MAX_DEPTH", 1)
    result = scan_path(home, home=home)
    assert not result.complete
    assert "depth limit" in result.issues[0].reason


def test_fifo_is_not_opened(home: Path) -> None:
    cache = artifact(home / "__pycache__")
    os.mkfifo(cache / "pipe")
    candidate = scan_path(home, home=home).candidates[0]
    assert candidate.apparent_bytes == len(b"generated artifact")
