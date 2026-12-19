"""Typed report and discovery records shared by the engine and CLI."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class Risk(StrEnum):
    SAFE = "SAFE"
    REVIEW = "REVIEW"
    PROTECTED = "PROTECTED"


@dataclass(frozen=True, slots=True)
class Rule:
    category: str
    risk: Risk
    reason: str


@dataclass(frozen=True, slots=True)
class Candidate:
    path: Path
    category: str
    risk: Risk
    reason: str
    allocated_bytes: int | None
    apparent_bytes: int | None
    complete: bool
    skipped_links: int = 0
    shared_files: int = 0


@dataclass(frozen=True, slots=True)
class ScanIssue:
    path: Path
    reason: str


@dataclass(frozen=True, slots=True)
class Disk:
    path: Path
    capacity_bytes: int
    used_bytes: int
    free_bytes: int


@dataclass(frozen=True, slots=True)
class ScanReport:
    root: Path
    disk: Disk
    candidates: tuple[Candidate, ...]
    issues: tuple[ScanIssue, ...]

    @property
    def complete(self) -> bool:
        """Whether the supported scope was traversed without IO errors."""
        return not self.issues

    def totals(self) -> dict[str, int]:
        """Attributed allocation, never a promise of reclaimable space."""
        return {
            risk.value: sum(c.allocated_bytes or 0 for c in self.candidates if c.risk == risk)
            for risk in Risk
        }
