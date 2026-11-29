#!/usr/bin/env python3
"""Fail the build when shipped code carries a copyleft licence (plan m2.4.4).

Trivy's licence scanner produces a JSON report; it classifies some licences as
"forbidden" but does not fail on GPL by default, and a generic `--severity` flag
is about vulnerabilities. This reads the report and applies the policy the plan
states:

* GPL / AGPL / SSPL / CPAL / OSL in a package that ships in the backend image or
  the app -> failure, no exceptions.
* LGPL / MPL / EPL -> allowed only when the package is a build/test dependency,
  because those are file-level copyleft and a dynamically linked library is fine.

Usage:
    trivy fs --scanners license --format json -o license.json .
    python scripts/check_license_report.py license.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# A licence name or SPDX id containing one of these is strong copyleft.
FORBIDDEN = re.compile(r"\b(A?GPL|SSPL|CPAL|OSL|EUPL|CDDL)\b", re.IGNORECASE)
# Weak copyleft: acceptable for a dependency, not for copied source.
WEAK = re.compile(r"\b(LGPL|MPL|EPL)\b", re.IGNORECASE)
# Paths that are not shipped: tests, dev tooling, CI, documentation.
NOT_SHIPPED = re.compile(r"(^|/)(tests?|scripts|docs|\.github|node_modules/\.bin)(/|$)", re.IGNORECASE)
# Build-only packages: they run while the bundle is produced and never ship.
BUILD_ONLY = re.compile(r"^lightningcss(-[a-z0-9-]+)?$", re.IGNORECASE)


def _verdict(licence: str) -> str:
    """Judge one licence string; `A OR B` passes when any alternative is permissive."""
    alternatives = [
        part.strip() for part in re.split(r"\s+OR\s+", licence, flags=re.IGNORECASE)
    ]
    verdicts = {
        "forbidden" if FORBIDDEN.search(part) else "weak" if WEAK.search(part) else "ok"
        for part in alternatives
    }
    if "ok" in verdicts:
        return "ok"
    return "forbidden" if "forbidden" in verdicts else "weak"


def _licenses(report: dict) -> list[dict]:
    out: list[dict] = []
    for result in report.get("Results") or []:
        for entry in result.get("Licenses") or []:
            out.append({
                "name": entry.get("Name") or "",
                "package": entry.get("PkgName") or "",
                "path": entry.get("FilePath") or result.get("Target") or "",
                "severity": entry.get("Severity") or "",
                "category": entry.get("Category") or "",
            })
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: check_license_report.py <trivy-license-json>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"check-licenses: {path} not found — run trivy first", file=sys.stderr)
        return 1
    report = json.loads(path.read_text(encoding="utf-8"))
    found = _licenses(report)
    if not found:
        print("check-licenses: no licence data in the report (nothing to judge)")
        return 0

    failures: list[str] = []
    for entry in found:
        name, where = entry["name"], entry["package"] or entry["path"]
        verdict = _verdict(name)
        if verdict == "forbidden":
            failures.append(f"{where}: {name} (strong copyleft, not allowed in shipped code)")
        elif verdict == "weak" and not (
            NOT_SHIPPED.search(entry["path"]) or BUILD_ONLY.match(entry["package"])
        ):
            failures.append(f"{where}: {name} (weak copyleft outside a dev/test path)")

    if failures:
        print("check-licenses: copyleft in shipped code")
        for line in sorted(set(failures)):
            print(f"  {line}")
        print("Replace the dependency, or exclude it from the shipped image and record why in the PR.")
        return 1

    print(f"check-licenses: {len(found)} licence findings, no copyleft in shipped code")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
