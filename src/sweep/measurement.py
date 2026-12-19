"""Measure allocation without opening file contents, following links or running tools."""

import stat
from dataclasses import dataclass, field
from pathlib import Path

from sweep.models import Candidate, Risk, Rule, ScanIssue
from sweep.safety import protection
from sweep.scanners.filesystem import Entry, walk


@dataclass(slots=True)
class Measurement:
    home: Path
    seen: set[tuple[int, int]]
    allocated: int = 0
    apparent: int = 0
    links: int = 0
    shared: int = 0
    protected: bool = False
    local_seen: set[tuple[int, int]] = field(default_factory=set)

    def visit(self, entry: Entry) -> bool:
        metadata = entry.metadata
        if stat.S_ISLNK(metadata.st_mode):
            self.links += 1
            return False
        if protection(entry.path, self.home):
            self.protected = True
            return False
        if not (entry.is_directory or stat.S_ISREG(metadata.st_mode)):
            return False
        identity = (metadata.st_dev, metadata.st_ino)
        if identity in self.seen or identity in self.local_seen:
            self.shared += 1
            return False
        self.local_seen.add(identity)
        self.allocated += metadata.st_blocks * 512
        if stat.S_ISREG(metadata.st_mode):
            self.apparent += metadata.st_size
        return entry.is_directory


def measure(
    path: Path,
    rule: Rule,
    home: Path,
    seen: set[tuple[int, int]],
    issues: list[ScanIssue],
) -> Candidate:
    if rule.risk == Risk.PROTECTED:
        return Candidate(path, rule.category, rule.risk, rule.reason, None, None, True)
    measurement = Measurement(home, seen)
    before = len(issues)
    walk(path, measurement.visit, issues)
    complete = len(issues) == before
    risk: Risk = rule.risk
    reason = rule.reason
    if measurement.protected:
        risk = Risk.PROTECTED
        reason += " Contains protected data; contents of protected entries were excluded."
    seen.update(measurement.local_seen)
    if not complete:
        reason += " Size is a lower bound because some metadata was unavailable."
        if risk == Risk.SAFE:
            risk = Risk.REVIEW
    return Candidate(
        path,
        rule.category,
        risk,
        reason,
        measurement.allocated,
        measurement.apparent,
        complete,
        measurement.links,
        measurement.shared,
    )
