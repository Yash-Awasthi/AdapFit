#!/usr/bin/env python3
"""Mutation testing for the safety-critical modules (plan m2.2.2).

`mutmut` refuses to run on native Windows (it needs POSIX forking), and a gate
that only works on one developer's machine is not a gate. This runner uses the
same idea with the smallest possible machinery: parse the module, apply one
semantic mutation at a time, re-run a *scoped* pytest selection, and record
whether the tests noticed.

Usage:
    python -m scripts.mutate                 # whole configured target set
    python -m scripts.mutate --only crypto   # one target
    python -m scripts.mutate --list          # mutants per target, no run
    python -m scripts.mutate --json out.json

Targets and their test selections live in `scripts/mutation_targets.json`. A
target whose file is missing from the config is a failure: renaming a safety
module must not quietly remove it from mutation coverage.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
CONFIG = BACKEND / "scripts" / "mutation_targets.json"

# Operator names are recorded next to every survivor so a reader can decide
# quickly whether the mutant is equivalent or a real test gap.
_COMPARE_SWAP = {
    ast.Lt: (ast.LtE, "< -> <="),
    ast.LtE: (ast.Lt, "<= -> <"),
    ast.Gt: (ast.GtE, "> -> >="),
    ast.GtE: (ast.Gt, ">= -> >"),
    ast.Eq: (ast.NotEq, "== -> !="),
    ast.NotEq: (ast.Eq, "!= -> =="),
    ast.In: (ast.NotIn, "in -> not in"),
    ast.NotIn: (ast.In, "not in -> in"),
    ast.Is: (ast.IsNot, "is -> is not"),
    ast.IsNot: (ast.Is, "is not -> is"),
}


@dataclass(frozen=True)
class Mutant:
    line: int
    col: int
    operator: str
    description: str

    @property
    def key(self) -> str:
        return f"{self.line}:{self.col}:{self.operator}"


def _mutants(tree: ast.AST, source: str) -> list[Mutant]:
    """Collect every site the operators below can change, deterministically."""
    found: list[Mutant] = []

    def add(node: ast.AST, operator: str, description: str) -> None:
        found.append(Mutant(node.lineno, node.col_offset, operator, description))

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and type(node.ops[0]) in _COMPARE_SWAP:
            _, description = _COMPARE_SWAP[type(node.ops[0])]
            add(node, "compare", description)
        elif isinstance(node, ast.BoolOp):
            add(node, "boolop", "and -> or" if isinstance(node.op, ast.And) else "or -> and")
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            add(node, "not", "drop 'not'")
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                add(node, "bool_const", f"{node.value} -> {not node.value}")
            elif isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if isinstance(node.value, int) and 0 <= abs(node.value) <= 10000:
                    add(node, "number", f"{node.value} -> {node.value + 1}")
            elif isinstance(node.value, str) and 0 < len(node.value) <= 40 and not node.value.startswith("_"):
                add(node, "string", f"{node.value!r} -> ''")
    return sorted(found, key=lambda m: (m.line, m.col, m.operator))


def _apply(source: str, mutant: Mutant) -> str:
    """Apply one mutant and return the new source. Site identity is (line, col)."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if getattr(node, "lineno", None) != mutant.line or getattr(node, "col_offset", None) != mutant.col:
            continue

        if mutant.operator == "compare" and isinstance(node, ast.Compare):
            new_op, _ = _COMPARE_SWAP[type(node.ops[0])]
            node.ops[0] = new_op()
        elif mutant.operator == "boolop" and isinstance(node, ast.BoolOp):
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        elif mutant.operator == "not" and isinstance(node, ast.UnaryOp):
            # Replacing `not x` with `x` keeps the expression valid.
            operand = node.operand
            return _replace_span(source, node, ast.unparse(operand))
        elif mutant.operator == "bool_const" and isinstance(node, ast.Constant):
            node.value = not node.value
        elif mutant.operator == "number" and isinstance(node, ast.Constant):
            node.value = node.value + 1
        elif mutant.operator == "string" and isinstance(node, ast.Constant):
            node.value = ""
        else:
            continue
        return ast.unparse(ast.fix_missing_locations(tree))

    raise RuntimeError(f"mutant site disappeared: {mutant}")


def _replace_span(source: str, node: ast.AST, replacement: str) -> str:
    """Replace one node's source text in place, preserving everything else."""
    lines = source.splitlines(keepends=True)
    start_line, start_col = node.lineno - 1, node.col_offset
    end_line, end_col = node.end_lineno - 1, node.end_col_offset
    if start_line == end_line:
        return "".join(lines[:start_line]) + lines[start_line][:start_col] + replacement + lines[start_line][end_col:]
    head = lines[start_line][:start_col] + replacement
    return "".join(lines[:start_line]) + head + "".join(lines[end_line + 1 :])


def _drop_bytecode(module: Path) -> None:
    """Delete the module's cached bytecode before every mutant.

    CPython invalidates a .pyc on (source mtime in whole seconds, size). A mutation
    that keeps the file size and lands inside the same second would otherwise reuse
    the *previous* mutant's bytecode, and the tests would run the wrong module —
    which looks exactly like a surviving mutant.
    """
    cache = module.parent / "__pycache__"
    if not cache.is_dir():
        return
    stem = module.stem
    for cached in cache.glob(f"{stem}.*.pyc"):
        cached.unlink(missing_ok=True)


def _run_tests(selection: list[str], timeout: int) -> tuple[bool, str]:
    """Return (passed, output tail). A crash counts as killed, same as a failure."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", *selection, "-x", "-q", "-p", "no:warnings", "-p", "no:cacheprovider"],
            cwd=BACKEND,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout"
    tail = (proc.stdout or "").strip().splitlines()[-1:] or [""]
    return proc.returncode == 0, tail[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="target name from mutation_targets.json")
    parser.add_argument("--list", action="store_true", help="print mutant counts, run nothing")
    parser.add_argument("--json", help="write the full result set here")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--budget", type=int, default=0, help="stop after N mutants (0 = all)")
    parser.add_argument("--start", type=int, default=1, help="first mutant index to run (1-based)")
    args = parser.parse_args()

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    targets = config["targets"]
    if args.only:
        if args.only not in targets:
            print(f"mutate: no such target {args.only!r}; known: {', '.join(sorted(targets))}")
            return 1
        targets = {args.only: targets[args.only]}

    report: dict[str, dict] = {}
    total_killed = total_survived = 0

    for name, target in targets.items():
        path = BACKEND / target["file"]
        if not path.exists():
            print(f"mutate: {name}: {target['file']} does not exist — move the target, do not delete it")
            return 1
        source = path.read_text(encoding="utf-8")
        mutants = _mutants(ast.parse(source), source)
        if not mutants and not args.list:
            print(
                f"mutate: {name}: no mutation sites in {target['file']} - a re-export shim would score 100% without testing anything"
            )
            return 1
        if args.list:
            print(f"{name}: {len(mutants)} mutants in {target['file']}")
            continue

        killed: list[str] = []
        survived: list[Mutant] = []
        started = time.time()
        for index, mutant in enumerate(mutants, start=1):
            if index < args.start:
                continue
            if args.budget and len(killed) + len(survived) >= args.budget:
                break
            mutated = _apply(source, mutant)
            _drop_bytecode(path)
            path.write_text(mutated, encoding="utf-8")
            try:
                passed, note = _run_tests(target["tests"], args.timeout)
            finally:
                path.write_text(source, encoding="utf-8")
            if passed:
                survived.append(mutant)
            else:
                killed.append(mutant.key)
            if index % 25 == 0:
                print(f"  {name}: {index}/{len(mutants)} ({len(survived)} survived)")

        total = len(killed) + len(survived)
        score = round(100.0 * len(killed) / total, 1) if total else 100.0
        total_killed += len(killed)
        total_survived += len(survived)
        report[name] = {
            "file": target["file"],
            "tests": target["tests"],
            "mutants": total,
            "killed": len(killed),
            "survived": len(survived),
            "score": score,
            "survivors": [
                {"line": m.line, "col": m.col, "operator": m.operator, "description": m.description} for m in survived
            ],
            "seconds": round(time.time() - started, 1),
        }
        print(f"{name}: {len(killed)}/{total} killed ({score}%) in {report[name]['seconds']}s")

    if args.list:
        return 0

    overall = (
        round(100.0 * total_killed / (total_killed + total_survived), 1) if total_killed + total_survived else 100.0
    )
    report["_summary"] = {"killed": total_killed, "survived": total_survived, "score": overall}
    print(f"mutation score: {overall}% ({total_killed} killed, {total_survived} survived)")

    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json}")

    # The gate is a floor, not perfection: survivors are allowed only when they are
    # listed in mutation_targets.json under "accepted_equivalent".
    accepted = {entry["key"] for entry in config.get("accepted_equivalent", [])}

    def _ascii(value: str) -> str:
        return value.encode("unicode_escape", "backslashreplace").decode("ascii")

    unexplained = [
        _ascii(f"{name} {s['line']}:{s['col']}:{s['operator']} {s['description']}")
        for name, result in report.items()
        if name != "_summary"
        for s in result["survivors"]
        if f"{name}:{s['line']}:{s['col']}:{s['operator']}" not in accepted
    ]
    if unexplained:
        print("mutate: surviving mutants without an accepted-equivalent entry:")
        for line in unexplained:
            print(f"  {line}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
