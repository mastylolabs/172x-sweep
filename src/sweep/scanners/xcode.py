from pathlib import Path

from sweep.models import Risk, Rule


def locations(home: Path) -> dict[Path, Rule]:
    return {
        home / "Library/Developer/Xcode/DerivedData": Rule(
            "Xcode DerivedData",
            Risk.SAFE,
            "Generated Xcode build and index data.",
        ),
        home / "Library/Developer/Xcode/Archives": Rule(
            "Xcode archives",
            Risk.PROTECTED,
            "Release archives and symbols may be irreplaceable.",
        ),
        home / "Library/Developer/Xcode/iOS DeviceSupport": Rule(
            "Xcode device support",
            Risk.REVIEW,
            "May still be needed for device debugging.",
        ),
        home / "Library/Developer/CoreSimulator": Rule(
            "Xcode simulators",
            Risk.REVIEW,
            "Contains simulator devices and their application data.",
        ),
    }
