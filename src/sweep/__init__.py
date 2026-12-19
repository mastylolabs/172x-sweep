"""172X Sweep: metadata-only disk inventory, with no cleanup operations."""

__version__ = "0.1.0"


def main() -> None:
    """Load the console application only when requested."""
    from sweep.cli import app

    app()
