import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sweep.cli import app
from sweep.models import Disk, ScanIssue, ScanReport
from tests.conftest import artifact

runner = CliRunner()


def test_json_report(home: Path) -> None:
    artifact(home / "__pycache__")
    result = runner.invoke(app, ["scan", str(home), "--json"])
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["schema_version"] == 1
    assert report["read_only"] is True
    assert report["complete"] is True
    assert report["candidates"][0]["risk"] == "SAFE"


def test_default_scan_uses_home(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    artifact(home / "__pycache__")
    monkeypatch.setenv("HOME", str(home))
    result = runner.invoke(app, ["scan", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["root"] == str(home)


def test_rich_report_and_markup_in_path(home: Path) -> None:
    path = artifact(home / "[red]project[/red]/dist")
    result = runner.invoke(app, ["scan", str(path)])
    assert result.exit_code == 0, result.output
    assert "172X Sweep" in result.stdout
    assert "REVIEW" in result.stdout
    assert "capacity" in result.stdout
    assert "guaranteed recovery" in result.stdout


@pytest.mark.parametrize("arguments", [["clean"], ["scan", "--delete"], ["scan", "--apply"]])
def test_no_mutating_commands_or_flags(arguments: list[str]) -> None:
    result = runner.invoke(app, arguments)
    assert result.exit_code == 2


def test_invalid_path_returns_usage_error(home: Path) -> None:
    result = runner.invoke(app, ["scan", str(home / "missing"), "--json"])
    assert result.exit_code == 2
    assert not result.stdout
    assert "Cannot scan" in result.stderr


def test_partial_scan_has_machine_readable_report_and_nonzero_exit(
    home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def partial(_path: Path | None) -> ScanReport:
        return ScanReport(
            home, Disk(home, 100, 50, 50), (), (ScanIssue(home, "Permission denied"),)
        )

    monkeypatch.setattr("sweep.cli.scan_path", partial)
    result = runner.invoke(app, ["scan", str(home), "--json"])
    assert result.exit_code == 1
    assert json.loads(result.stdout)["complete"] is False


def test_scan_performs_no_mutation_or_process_execution(home: Path) -> None:
    cache = artifact(home / "__pycache__")
    sentinel = cache / "payload"
    before = sentinel.read_bytes(), sentinel.stat().st_mtime_ns
    script = """
import os, sys
from pathlib import Path
from sweep.scanner import scan_path
def audit(event, args):
    forbidden = {'os.remove', 'os.rename', 'os.mkdir', 'os.rmdir', 'os.chmod', 'os.chown',
                 'os.utime', 'os.link', 'os.symlink', 'os.truncate', 'subprocess.Popen',
                 'os.system', 'socket.connect'}
    if event in forbidden:
        raise AssertionError(event)
    if event == 'open':
        _, mode, flags = args
        assert not (flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        assert mode is None, 'File content opened through the Python IO API'
sys.addaudithook(audit)
report = scan_path(Path(sys.argv[1]), home=Path(sys.argv[1]))
assert report.complete
assert len(report.candidates) == 1
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", script, str(home)],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert result.returncode == 0, result.stderr
    assert before == (sentinel.read_bytes(), sentinel.stat().st_mtime_ns)
