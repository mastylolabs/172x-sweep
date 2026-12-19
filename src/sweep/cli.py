"""Typer adapter; all reporting goes to stdout/stderr, never a file."""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from sweep.models import Risk, ScanReport
from sweep.scanner import scan_path

app = typer.Typer(
    name="sweep",
    help="172X Sweep — read-only developer disk inventory.",
    add_completion=False,
    no_args_is_help=True,
)


def create_app() -> typer.Typer:
    """Expose the product through 172x.commands without starting a scan."""
    return app


@app.callback()
def root() -> None:
    """Keep scan an explicit subcommand even while it is the only command."""


def size_label(value: int | None) -> str:
    if value is None:
        return "not measured"
    size = float(value)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return "unavailable"


def render(report: ScanReport, console: Console) -> None:
    console.print("172X Sweep • read-only", style="bold cyan")
    console.print(Text(f"Scope: {report.root}"))
    disk = report.disk
    console.print(
        f"Disk: {size_label(disk.capacity_bytes)} capacity · "
        f"{size_label(disk.used_bytes)} used · {size_label(disk.free_bytes)} available"
    )
    table = Table("Status", "Allocated", "Category / reason", "Path", expand=True)
    colors = {Risk.SAFE: "green", Risk.REVIEW: "yellow", Risk.PROTECTED: "red"}
    for candidate in report.candidates:
        amount = size_label(candidate.allocated_bytes)
        if not candidate.complete:
            amount += "+"
        table.add_row(
            Text(candidate.risk.value, style=colors[candidate.risk]),
            amount,
            Text(f"{candidate.category}\n{candidate.reason}"),
            Text(str(candidate.path)),
        )
    console.print(table)
    for risk, total in report.totals().items():
        console.print(f"{risk}: {size_label(total)} attributed allocation")
    console.print(
        "Allocation is not guaranteed recovery. Protected paths are excluded from cleanup "
        "consideration. Symlinks are not followed; hard links are counted once."
    )
    if not report.candidates:
        console.print("No recognized candidates in this scope.")
    if report.issues:
        console.print(
            f"Partial scan: {len(report.issues)} issue(s); sizes may be lower bounds.",
            style="yellow",
        )
        for issue in report.issues:
            console.print(Text(f"  {issue.path}: {issue.reason}"))


@app.command()
def scan(
    path: Annotated[
        Path | None,
        typer.Argument(
            help="Directory to inspect. Default: home, with selective Library scanning.",
        ),
    ] = None,
    json_output: Annotated[
        bool, typer.Option("--json", help="Emit a versioned JSON report.")
    ] = False,
) -> None:
    """Discover and measure candidates without changing files or running services."""
    try:
        report = scan_path(path)
    except (OSError, ValueError) as exc:
        Console(stderr=True).print(Text(f"Cannot scan: {exc}"))
        raise typer.Exit(2) from exc
    if json_output:
        payload = {
            "schema_version": 1,
            "product": "172X Sweep",
            "read_only": True,
            **asdict(report),
            "complete": report.complete,
            "allocated_totals": report.totals(),
        }
        typer.echo(json.dumps(payload, default=str, indent=2))
    else:
        render(report, Console())
    if not report.complete:
        raise typer.Exit(1)
