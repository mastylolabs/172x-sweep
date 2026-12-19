import json
from collections.abc import Callable
from importlib.metadata import entry_points
from pathlib import Path
from typing import cast

import pytest
import typer
from typer.testing import CliRunner

from sweep.models import ScanReport
from tests.conftest import artifact


def plugin_app() -> typer.Typer:
    registered = entry_points(group="172x.commands", name="sweep")
    assert len(registered) == 1
    factory = cast(Callable[[], typer.Typer], next(iter(registered)).load())
    return factory()


def test_plugin_factory_does_not_start_scan(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected_scan(_path: Path | None = None) -> ScanReport:
        raise AssertionError("Plugin discovery must not scan the filesystem")

    monkeypatch.setattr("sweep.cli.scan_path", unexpected_scan)
    assert isinstance(plugin_app(), typer.Typer)


def test_registered_plugin_supports_namespaced_scan(home: Path) -> None:
    artifact(home / "__pycache__")
    umbrella = typer.Typer()
    umbrella.add_typer(plugin_app(), name="sweep")
    result = CliRunner().invoke(umbrella, ["sweep", "scan", str(home), "--json"])
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["read_only"] is True
    assert report["candidates"][0]["risk"] == "SAFE"
