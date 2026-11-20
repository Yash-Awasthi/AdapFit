#!/usr/bin/env python3
"""Coverage ratchet: the numbers in coverage_floor.json may only go up.

Run after `pytest --cov=app --cov-branch --cov-report=json:coverage-summary.json`:

    uv run python -m scripts.coverage_gate coverage-summary.json

`total` is the whole-app branch-aware percentage. `modules` holds the files where
a gap is a safety gap, each with its own floor. A module that disappears from the
report is a failure too: renaming a safety module must not move it out from under
its floor.
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
FLOOR_FILE = BACKEND / "scripts" / "coverage_floor.json"


def _summary(report: dict) -> dict[str, dict[str, float]]:
    """Map module path -> {percent, statements} from a coverage.py JSON report."""
    out: dict[str, dict[str, float]] = {}
    for path, value in report["files"].items():
        norm = path.replace("\\", "/")
        s = value["summary"]
        out[norm] = {"percent": round(s["percent_covered"], 2), "statements": s["num_statements"]}
    return out


def main() -> int:
    report_path = Path(sys.argv[1] if len(sys.argv) > 1 else BACKEND / "coverage-summary.json")
    if not report_path.exists():
        print(f"coverage_gate: {report_path} not found — run pytest with --cov-report=json first")
        return 1

    floors = json.loads(FLOOR_FILE.read_text(encoding="utf-8"))
    raw = json.loads(report_path.read_text(encoding="utf-8"))
    files = _summary(raw)
    total = round(raw["totals"]["percent_covered"], 2)

    # Floors are recorded rounded down, so hitting the floor exactly passes.
    def below(measured: float, floor: float) -> bool:
        return measured + 1e-9 < floor

    failures: list[str] = []

    if below(total, floors["total"]):
        failures.append(f"{total:.2f}% total < the recorded floor of {floors['total']}%")

    for module, floor in floors["modules"].items():
        if module not in files:
            failures.append(
                f"{module} is missing from the report — it was renamed or deleted; move its floor to the new path"
            )
        elif below(files[module]["percent"], floor):
            failures.append(f"{module} {files[module]['percent']:.2f}% < {floor}%")

    if failures:
        print("coverage_gate: coverage fell below the recorded floor")
        for line in failures:
            print(f"  {line}")
        print("Raise the floor when coverage rises; never lower it to make a build pass.")
        return 1

    print(f"coverage_gate: {total:.2f}% total >= {floors['total']}%; {len(floors['modules'])} module floors met")
    return 0


if __name__ == "__main__":
    sys.exit(main())
