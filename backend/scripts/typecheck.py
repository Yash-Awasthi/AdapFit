#!/usr/bin/env python3
"""Strict type checking, grown file by file.

`mypy --strict app/core` does not pass yet (measured: 451 errors in 24 of 39
files), so the gate covers the files that are already clean instead of turning
the check off. `typecheck_files.json` is that list. A file is added when it
reaches zero errors and is never removed — the point is that the number can only
go up.

Run with no arguments to check the list, or `--status` to print the current
per-file error counts so the next file to pay off is visible.
"""

import json
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
MANIFEST = BACKEND / "scripts" / "typecheck_files.json"
TARGETS = ["app/core", "app/middleware"]


def _mypy(paths: list[str]) -> tuple[int, list[str]]:
    """Run mypy on `paths` and return (exit code, output lines)."""
    proc = subprocess.run(
        [sys.executable, "-m", "mypy", *paths],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, (proc.stdout + proc.stderr).splitlines()


def _manifest() -> list[str]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]


def check() -> int:
    files = _manifest()

    missing = [f for f in files if not (BACKEND / f).exists()]
    if missing:
        print(f"typecheck: {len(missing)} file(s) in the manifest no longer exist: {', '.join(missing)}")
        print("A renamed file must be replaced in scripts/typecheck_files.json, not dropped.")
        return 1

    code, output = _mypy(files)
    if code != 0:
        print("\n".join(output))
        return 1

    print(f"typecheck: {len(files)} files clean under --strict")
    return 0


def status() -> int:
    """Per-file error count for every module in the target directories."""
    roots = [p for target in TARGETS for p in sorted((BACKEND / target).rglob("*.py"))]
    rows: list[tuple[int, str]] = []
    for path in roots:
        rel = path.relative_to(BACKEND).as_posix()
        code, output = _mypy(["--follow-imports=silent", rel])
        count = 0 if code == 0 else sum(1 for line in output if ": error: " in line)
        rows.append((count, rel))

    rows.sort()
    clean = sum(1 for count, _rel in rows if count == 0)
    for count, rel in rows:
        print(f"{count:5d}  {rel}")
    print(f"\n{clean}/{len(rows)} files clean; {sum(c for c, _ in rows)} errors in the rest")
    return 0


def main() -> int:
    if "--status" in sys.argv:
        return status()
    return check()


if __name__ == "__main__":
    sys.exit(main())
