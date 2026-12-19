from pathlib import Path

import pytest


@pytest.fixture
def home(tmp_path: Path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def artifact(path: Path, *, payload: bytes = b"generated artifact") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "payload").write_bytes(payload)
    return path
