from pathlib import Path

import pytest

from sweep.models import Risk
from sweep.scanner import scan_path
from tests.conftest import artifact


@pytest.mark.parametrize(
    ("name", "risk"),
    [
        ("__pycache__", Risk.SAFE),
        (".pytest_cache", Risk.SAFE),
        (".ruff_cache", Risk.SAFE),
        (".mypy_cache", Risk.SAFE),
        (".tox", Risk.SAFE),
        (".nox", Risk.SAFE),
        (".venv", Risk.REVIEW),
        ("venv", Risk.REVIEW),
        ("env", Risk.REVIEW),
        ("node_modules", Risk.SAFE),
        (".next", Risk.SAFE),
        (".nuxt", Risk.SAFE),
        (".turbo", Risk.SAFE),
        (".parcel-cache", Risk.SAFE),
        (".vite", Risk.SAFE),
        (".pnpm-store", Risk.SAFE),
        ("target", Risk.SAFE),
        ("build", Risk.REVIEW),
        ("dist", Risk.REVIEW),
    ],
)
def test_project_artifacts(home: Path, name: str, risk: Risk) -> None:
    project = home / "dev/project"
    expected = artifact(project / name)
    (project / "package.json").write_text("{}")
    (project / "Cargo.toml").write_text("[package]")
    result = scan_path(project, home=home)
    assert result.complete
    assert len(result.candidates) == 1
    candidate = result.candidates[0]
    assert (candidate.path, candidate.risk) == (expected, risk)
    assert candidate.apparent_bytes == len(b"generated artifact")


@pytest.mark.parametrize(
    ("relative", "risk", "category"),
    [
        (".cache/uv", Risk.SAFE, "Python package cache"),
        (".cache/pip", Risk.SAFE, "Python package cache"),
        ("Library/Caches/pip", Risk.SAFE, "Python package cache"),
        (".npm/_cacache", Risk.SAFE, "Node package cache"),
        (".npm/_npx", Risk.SAFE, "Node package cache"),
        ("Library/Caches/Yarn", Risk.SAFE, "Node package cache"),
        ("Library/pnpm/store", Risk.SAFE, "Node package cache"),
        ("Library/Caches/Homebrew", Risk.SAFE, "Homebrew cache"),
        ("Library/Developer/Xcode/DerivedData", Risk.SAFE, "Xcode DerivedData"),
        ("Library/Developer/Xcode/iOS DeviceSupport", Risk.REVIEW, "Xcode device support"),
        ("Library/Developer/CoreSimulator", Risk.REVIEW, "Xcode simulators"),
        ("Library/Developer/Xcode/Archives", Risk.PROTECTED, "Xcode archives"),
        ("Library/Containers/com.docker.docker/Data", Risk.REVIEW, "Docker Desktop data"),
        ("Library/Group Containers/group.com.docker", Risk.REVIEW, "Docker Desktop data"),
        (".docker/desktop", Risk.REVIEW, "Docker Desktop data"),
        (".colima", Risk.REVIEW, "Colima data"),
        ("Library/Caches/com.example", Risk.REVIEW, "macOS application cache"),
    ],
)
def test_home_scanners(home: Path, relative: str, risk: Risk, category: str) -> None:
    expected = artifact(home / relative)
    result = scan_path(home=home)
    assert result.complete
    assert len(result.candidates) == 1
    assert (
        result.candidates[0].path,
        result.candidates[0].risk,
        result.candidates[0].category,
    ) == (expected, risk, category)


def test_explicit_scope_does_not_pull_in_home_caches(home: Path) -> None:
    artifact(home / ".cache/uv")
    project = artifact(home / "dev/source")
    result = scan_path(project, home=home)
    assert not result.candidates
    assert result.disk.capacity_bytes > 0
    assert 0 <= result.disk.free_bytes <= result.disk.capacity_bytes


def test_source_target_directory_is_not_a_rust_build(home: Path) -> None:
    artifact(home / "project/target")
    result = scan_path(home, home=home)
    assert not result.candidates


def test_unmarked_node_modules_requires_review(home: Path) -> None:
    artifact(home / "node_modules")
    assert scan_path(home, home=home).candidates[0].risk == Risk.REVIEW


def test_nested_candidates_are_not_counted_twice(home: Path) -> None:
    outer = artifact(home / "project/node_modules")
    artifact(outer / "dependency/node_modules")
    artifact(outer / "dependency/dist")
    result = scan_path(home, home=home)
    assert [candidate.path for candidate in result.candidates] == [outer]
    assert result.candidates[0].apparent_bytes == 3 * len(b"generated artifact")


def test_known_ancestor_rule_applies_to_explicit_subtree(home: Path) -> None:
    path = artifact(home / ".colima/default/build")
    candidate = scan_path(path, home=home).candidates[0]
    assert candidate.category == "Colima data"
    assert candidate.risk == Risk.REVIEW


def test_library_is_selective_for_home_but_explicit_paths_are_inspected(home: Path) -> None:
    path = artifact(home / "Library/Application Support/Other/build")
    assert not scan_path(home, home=home).candidates
    assert scan_path(path.parent, home=home).candidates[0].path == path


@pytest.mark.parametrize("name", ["absent", "plain-file"])
def test_invalid_root_is_an_error(home: Path, name: str) -> None:
    (home / "plain-file").write_text("source")
    with pytest.raises(OSError):
        scan_path(home / name, home=home)
