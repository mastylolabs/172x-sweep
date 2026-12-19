from pathlib import Path

from sweep.models import Risk, Rule


def locations(home: Path) -> dict[Path, Rule]:
    return {
        home / ".colima": Rule(
            "Colima data",
            Risk.REVIEW,
            "VMs and configuration may contain unique volumes. Activity is not inferred.",
        )
    }
