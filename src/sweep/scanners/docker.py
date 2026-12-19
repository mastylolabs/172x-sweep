from pathlib import Path

from sweep.models import Risk, Rule


def locations(home: Path) -> dict[Path, Rule]:
    rule = Rule(
        "Docker Desktop data",
        Risk.REVIEW,
        "VM/container data may include unique volumes. Running/orphan status is not inferred.",
    )
    return {
        home / p: rule
        for p in (
            "Library/Containers/com.docker.docker/Data",
            "Library/Group Containers/group.com.docker",
            "Library/Application Support/Docker Desktop",
            ".docker/desktop",
        )
    }
