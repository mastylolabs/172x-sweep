import os
import subprocess
import sys
from pathlib import Path


def test_installed_command_disables_bytecode_before_import(tmp_path: Path) -> None:
    # A fresh package makes this detect even the first import, without cached pyc files.
    package = tmp_path / "sweep"
    package.mkdir()
    (package / "__init__.py").write_text(
        "import sys\nassert sys.dont_write_bytecode\ndef main(): print('read-only bootstrap')\n"
    )
    command = Path(sys.executable).parent / "sweep"
    environment = {"PATH": os.defpath, "PYTHONPATH": str(tmp_path)}
    result = subprocess.run(
        [str(command)], capture_output=True, text=True, check=False, env=environment, cwd=tmp_path
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "read-only bootstrap"
    assert not list(tmp_path.rglob("*.pyc"))
