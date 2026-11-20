"""Inventory every stateful service so no user record lives only in one process.

`app/core/durable.py` persists a service's dicts by wrapping them, but a service
only gets that treatment if it is registered with `shared(...)` or `per_user(...)`
at the bottom of its module. Everything else keeps its records in a plain
`self.<attr> = {}` that dies with the process and is invisible to the second
worker. This script makes the difference measurable.

Definitions, applied by the scanner below (they are repeated in the generated
document so a reader never has to guess):

  stateful attribute
      Assigned a mutable container inside a class `__init__`: a dict/list/set
      literal, or a call to dict/list/set/defaultdict/deque/Counter/OrderedDict.
      Attributes holding scalars, models or clients are not state.

  mutation
      The attribute is written outside its `__init__` assignment: item assignment,
      `del`, augmented assignment, reassignment, or a mutating method call
      (`append`, `update`, ...). No mutation and no durable registration means the
      attribute is a lookup table built once at construction.

  durable
      The attribute name appears in the `state=()` tuple of a `durable.shared(...)`
      call, or is assigned a `durable.durable_dict(...)`, or the service class is
      wrapped in `per_user(...)`, whose proxy persists every instance through
      `app.core.durable`.

  user-keyed
      Some mutation of the attribute is subscripted by an expression that mentions
      `user_id` (or `uid`). That is the shape of "one record per person".

  personal data
      User-keyed, or the attribute name matches PERSONAL_TOKENS.

  classification
      unused              never read or written after construction: a dead attribute
      durable             registered with durable and covered there
      read-only constant  read, but never mutated after construction
      cache-safe          private (leading `_`), mutable, not personal
      must-persist        mutable, personal, and not durable  <- the defect class

A recorded decision in `scripts/state_audit_decisions.json` overrides the rule for
one attribute and carries the reason, so a judgement call leaves a trace.

Usage:
    uv run python -m scripts.audit_service_state                # writes docs/STATE-AUDIT.md
    uv run python -m scripts.audit_service_state --check        # CI gate against the allowlist
    uv run python -m scripts.audit_service_state --write-allowlist  # re-record the allowlist
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
SERVICES = BACKEND / "app" / "services"
ENDPOINTS = BACKEND / "app" / "api" / "v1" / "endpoints"
DOC = BACKEND.parent / "docs" / "STATE-AUDIT.md"
ALLOWLIST = Path(__file__).resolve().parent / "state_audit_allowlist.json"
DECISIONS = Path(__file__).resolve().parent / "state_audit_decisions.json"

# Services live in five group packages (plan m3.2.3) and the flat path keeps a shim
# that swaps sys.modules. The shim marker is how a scanner tells the two apart, so a
# new shim needs no allowlist edit.
SHIM_MARKER = "_sys.modules[__name__] = _impl"


def service_files(services_dir: Path = SERVICES) -> list[Path]:
    """Every real service module, grouped or flat, shims excluded."""
    return sorted(
        path
        for path in Path(services_dir).rglob("*.py")
        if path.name != "__init__.py" and SHIM_MARKER not in path.read_text(encoding="utf-8")
    )


CONTAINER_CALLS = {
    "dict",
    "list",
    "set",
    "defaultdict",
    "deque",
    "Counter",
    "OrderedDict",
}

MUTATING_METHODS = {
    "append",
    "extend",
    "insert",
    "add",
    "discard",
    "remove",
    "update",
    "setdefault",
    "pop",
    "popitem",
    "clear",
    "sort",
    "reverse",
}

# A name carrying one of these words holds something a person would notice losing.
PERSONAL_TOKENS = {
    "alert",
    "bookmark",
    "chat",
    "check_in",
    "checkin",
    "contact",
    "conversation",
    "diary",
    "entry",
    "entries",
    "goal",
    "history",
    "invite",
    "journal",
    "log",
    "logs",
    "match",
    "matches",
    "medical",
    "medication",
    "message",
    "note",
    "notes",
    "plan",
    "plans",
    "preference",
    "profile",
    "profiles",
    "reading",
    "readings",
    "record",
    "records",
    "reminder",
    "report",
    "reports",
    "results",
    "schedule",
    "score",
    "scores",
    "session",
    "sessions",
    "symptom",
    "symptoms",
    "token",
    "tokens",
    "vital",
    "vitals",
    "workout",
    "workouts",
}


@dataclass
class StateAttr:
    name: str
    container: str
    owner: str = ""
    referenced: bool = False
    mutated: bool = False
    user_keyed: bool = False


def load_decisions() -> dict[str, dict[str, str]]:
    if not DECISIONS.exists():
        return {}
    return json.loads(DECISIONS.read_text(encoding="utf-8")).get("decisions", {})


@dataclass
class ServiceState:
    module: str
    classes: list[str] = field(default_factory=list)
    attrs: dict[str, StateAttr] = field(default_factory=dict)
    durable_attrs: set[str] = field(default_factory=set)
    per_user_classes: set[str] = field(default_factory=set)
    endpoints: list[str] = field(default_factory=list)
    decisions: dict[str, dict[str, str]] = field(default_factory=dict)

    def rule_classification(self, attr: StateAttr) -> str:
        if not attr.referenced:
            return "unused"
        if attr.name in self.durable_attrs or attr.owner in self.per_user_classes:
            return "durable"
        if not attr.mutated:
            return "read-only constant"
        if attr.name.startswith("_") and not attr.user_keyed and not _personal(attr):
            return "cache-safe"
        return "must-persist"

    def classification(self, attr: StateAttr) -> str:
        decision = self.decisions.get(f"{self.module}.{attr.name}")
        return decision["classification"] if decision else self.rule_classification(attr)

    def reason(self, attr: StateAttr) -> str:
        decision = self.decisions.get(f"{self.module}.{attr.name}")
        return decision.get("reason", "") if decision else ""

    def rows(self) -> list[tuple[str, str, str]]:
        return [
            (attr.name, self.classification(attr), "yes" if _personal(attr) else "no")
            for attr in sorted(self.attrs.values(), key=lambda a: a.name)
        ]


def _personal(attr: StateAttr) -> bool:
    if attr.user_keyed:
        return True
    parts = set(re.split(r"[^a-z0-9]+", attr.name.lower()))
    return bool(parts & PERSONAL_TOKENS)


def _container_name(value: ast.expr) -> str | None:
    if isinstance(value, ast.Dict):
        return "dict"
    if isinstance(value, ast.List):
        return "list"
    if isinstance(value, ast.Set):
        return "set"
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in CONTAINER_CALLS:
        return value.func.id
    return None


def _mentions_user_id(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and child.id in {"user_id", "uid"}:
            return True
        if isinstance(child, ast.Attribute) and child.attr in {"user_id", "uid"}:
            return True
    return False


def _self_attr(node: ast.AST) -> str | None:
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
        return node.attr
    return None


def _assigned_self_attr(stmt: ast.stmt) -> tuple[str, ast.expr | None, bool] | None:
    """(attribute name, assigned value, is a plain `self.x = value` rebind) for one statement."""
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        name = _self_attr(stmt.targets[0])
        return (name, stmt.value, True) if name else None
    if isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
        name = _self_attr(stmt.target)
        return (name, stmt.value, True) if name else None
    return None


def _root_chain(node: ast.expr) -> tuple[str | None, list[ast.expr]]:
    """(attribute named by `self.<attr>` at the root of the expression, its subscript keys).

    `self.quota_usage.setdefault(uid, {})["requests"] += 1` mutates `quota_usage`; the
    expression gives the attribute through a Call/Subscript chain, not directly.
    """
    slices: list[ast.expr] = []
    cur: ast.expr = node
    while True:
        if isinstance(cur, ast.Subscript):
            slices.append(cur.slice)
            cur = cur.value
        elif isinstance(cur, ast.Call):
            cur = cur.func
        elif isinstance(cur, ast.Attribute):
            if isinstance(cur.value, ast.Name) and cur.value.id == "self":
                return cur.attr, slices
            cur = cur.value
        else:
            return None, slices


def _scan_class(tree: ast.ClassDef) -> dict[str, StateAttr]:
    """Container attributes assigned in __init__ of one class, and whether they are mutated."""
    attrs: dict[str, StateAttr] = {}
    init_functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "__init__"]
    for init in init_functions:
        for stmt in ast.walk(init):
            assigned = _assigned_self_attr(stmt)
            if not assigned:
                continue
            name, value, plain = assigned
            container = _container_name(value) if value is not None else None
            if plain and container:
                attrs[name] = StateAttr(name, container, owner=tree.name)
    init_ids = {id(stmt) for init in init_functions for stmt in ast.walk(init)}

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "self"
            and node.attr in attrs
            and isinstance(node.ctx, ast.Load)
        ):
            attrs[node.attr].referenced = True
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AugAssign):
            targets = [node.target]
        elif isinstance(node, ast.Delete):
            targets = list(node.targets)
        for target in targets:
            name, path = _root_chain(target)
            if name in attrs:
                if not (not path and isinstance(node, ast.Assign) and id(node) in init_ids):
                    attrs[name].mutated = True
                if any(_mentions_user_id(key) for key in path):
                    attrs[name].user_keyed = True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in MUTATING_METHODS:
            name, path = _root_chain(node.func.value)
            if name in attrs:
                attrs[name].mutated = True
                if any(_mentions_user_id(arg) for arg in node.args) or any(_mentions_user_id(key) for key in path):
                    attrs[name].user_keyed = True
    return attrs


def _durable_registration(tree: ast.Module) -> tuple[set[str], set[str], set[str]]:
    """(attributes named in shared(state=...), classes wrapped in per_user, durable_dict attrs)."""
    shared_state: set[str] = set()
    per_user_classes: set[str] = set()
    durable_dict_attrs: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if name == "per_user":
            for arg in node.args:
                if isinstance(arg, ast.Name):
                    per_user_classes.add(arg.id)
                elif isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name):
                    per_user_classes.add(arg.func.id)
        elif name == "shared":
            for keyword in node.keywords:
                if keyword.arg == "state" and isinstance(keyword.value, (ast.Tuple, ast.List)):
                    for elt in keyword.value.elts:
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                            shared_state.add(elt.value)
        elif name == "durable_dict" and node.args:
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                durable_dict_attrs.add(first.value)
    return shared_state, per_user_classes, durable_dict_attrs


def _durable_dict_assignments(tree: ast.Module) -> set[str]:
    """`self.attr = durable_dict(...)` inside a class body."""
    found: set[str] = set()
    for node in ast.walk(tree):
        assigned = _assigned_self_attr(node)
        if not assigned:
            continue
        name, value, _plain = assigned
        if isinstance(value, ast.Call):
            func = value.func
            func_name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
            if func_name == "durable_dict":
                found.add(name)
    return found


def _endpoint_modules(module: str, sources: dict[str, str]) -> list[str]:
    patterns = [
        re.compile(rf"app\.services\.{re.escape(module)}\b"),
        re.compile(rf"app\.services import .*\b{re.escape(module)}\b"),
        re.compile(rf"from \.\.services\.{re.escape(module)}\b"),
        re.compile(rf"from \.\.services import .*\b{re.escape(module)}\b"),
    ]
    return sorted(name for name, text in sources.items() if any(p.search(text) for p in patterns))


def scan(services_dir: Path = SERVICES, endpoints_dir: Path = ENDPOINTS) -> dict[str, ServiceState]:
    decisions = load_decisions()
    endpoint_sources = {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted(Path(endpoints_dir).glob("*.py"))
        if path.name != "__init__.py"
    }
    report: dict[str, ServiceState] = {}
    for path in service_files(services_dir):
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        state = ServiceState(module=path.stem, decisions=decisions)
        shared_state, per_user_classes, durable_dict_attrs = _durable_registration(tree)
        state.per_user_classes = per_user_classes
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                attrs = _scan_class(node)
                if not attrs:
                    continue
                state.classes.append(node.name)
                state.attrs.update(attrs)
        if not state.attrs:
            continue
        state.durable_attrs = {a for a in state.attrs if a in shared_state or a in durable_dict_attrs}
        state.durable_attrs |= _durable_dict_assignments(tree)
        state.endpoints = _endpoint_modules(path.stem, endpoint_sources)
        report[path.stem] = state
    return report


def _totals(report: dict[str, ServiceState]) -> dict[str, int]:
    counts: dict[str, int] = {
        "durable": 0,
        "read-only constant": 0,
        "cache-safe": 0,
        "unused": 0,
        "must-persist": 0,
    }
    for state in report.values():
        for _name, classification, _personal in state.rows():
            counts[classification] += 1
    return counts


def render_markdown(report: dict[str, ServiceState]) -> str:
    counts = _totals(report)
    modules = [p.stem for p in service_files()]
    stateful = len(report)
    lines = [
        "# State audit — where every service keeps its records",
        "",
        "Generated by `uv run python -m scripts.audit_service_state`. Do not edit by hand:",
        "re-run the command. The scanner's definitions are in that script's docstring.",
        "",
        "| Measure | Value | Command |",
        "|---|---|---|",
        f"| Service modules | {len(modules)} | this scan (grouped, shims excluded) |",
        f"| Modules holding a mutable container attribute | {stateful} | this scan |",
        f"| Stateful attributes | {sum(counts.values())} | this scan |",
        f"| Classified `durable` | {counts['durable']} | this scan |",
        f"| Classified `read-only constant` | {counts['read-only constant']} | this scan |",
        f"| Classified `cache-safe` | {counts['cache-safe']} | this scan |",
        f"| Classified `unused` | {counts['unused']} | this scan |",
        f"| **Classified `must-persist`** | **{counts['must-persist']}** | this scan |",
        "",
        "`must-persist` is the defect class: a mutable attribute holding a person's",
        "records that only the local process knows about. Every row below is evidence",
        "for a migration in M1.1.2, and the allowlist check in m1.1.1.3 fails the build",
        "when a new one appears.",
        "",
        "## Per module",
        "",
        "| File | Class | Stateful attrs (classification) | Durable? | Personal data | Endpoint modules that write it |",
        "|---|---|---|---|---|---|",
    ]
    for module, state in sorted(report.items()):
        attrs = ", ".join(f"`{name}` ({classification})" for name, classification, _p in state.rows())
        personal = "yes" if any(p == "yes" for _n, _c, p in state.rows()) else "no"
        durable = "yes" if state.per_user_classes or state.durable_attrs else "no"
        endpoints = ", ".join(f"`{e}`" for e in state.endpoints) or "—"
        lines.append(f"| `{module}.py` | {', '.join(state.classes)} | {attrs} | {durable} | {personal} | {endpoints} |")
    lines += [
        "",
        "## Judgement calls",
        "",
        "Rows where a person, not the rule, decided. Every one is in",
        "`backend/scripts/state_audit_decisions.json` with its reason.",
        "",
        "| File | Attribute | Rule said | Decided | Reason |",
        "|---|---|---|---|---|",
    ]
    decided = 0
    for module, state in sorted(report.items()):
        for attr in sorted(state.attrs.values(), key=lambda a: a.name):
            if f"{module}.{attr.name}" not in state.decisions:
                continue
            decided += 1
            lines.append(
                f"| `{module}.py` | `{attr.name}` | {state.rule_classification(attr)} | "
                f"{state.classification(attr)} | {state.reason(attr)} |"
            )
    if not decided:
        lines.append("| — | none recorded | — | — | — |")
    lines += [
        "",
        "## Rows that must persist before the next release",
        "",
        "| File | Attribute | Personal data | Endpoints |",
        "|---|---|---|---|",
    ]
    defects = 0
    for module, state in sorted(report.items()):
        for name, classification, personal in state.rows():
            if classification != "must-persist":
                continue
            defects += 1
            endpoints = ", ".join(f"`{e}`" for e in state.endpoints) or "—"
            lines.append(f"| `{module}.py` | `{name}` | {personal} | {endpoints} |")
    if not defects:
        lines.append("| — | none | — | — |")
    lines.append("")
    return "\n".join(lines)


def _allowlist_rows(report: dict[str, ServiceState]) -> dict[str, dict[str, str]]:
    return {
        module: {name: classification for name, classification, _p in state.rows()}
        for module, state in sorted(report.items())
    }


def write_allowlist(report: dict[str, ServiceState]) -> None:
    payload = {
        "comment": "Recorded by `uv run python -m scripts.audit_service_state --write-allowlist`. A new stateful attribute in a service must be added here deliberately, after deciding where it lives after restart.",
        "services": _allowlist_rows(report),
    }
    ALLOWLIST.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def check(report: dict[str, ServiceState]) -> int:
    if not ALLOWLIST.exists():
        print(f"missing allowlist: {ALLOWLIST}", file=sys.stderr)
        return 1
    recorded = json.loads(ALLOWLIST.read_text(encoding="utf-8"))["services"]
    current = _allowlist_rows(report)
    problems: list[str] = []
    for module, attrs in current.items():
        if module not in recorded:
            for name, classification in attrs.items():
                problems.append(f"new service {module}.py: {name} ({classification})")
            continue
        for name, classification in attrs.items():
            if name not in recorded[module]:
                problems.append(f"new stateful attribute {module}.py: {name} ({classification})")
            elif recorded[module][name] != classification:
                problems.append(
                    f"classification changed {module}.py: {name} {recorded[module][name]} -> {classification}"
                )
    if problems:
        print("state audit drift — decide where this state lives after a restart, then re-record:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    recorded_decisions = load_decisions()
    current_keys = {f"{module}.{name}" for module, attrs in current.items() for name in attrs}
    stale = sorted(key for key in recorded_decisions if key not in current_keys)
    if stale:
        print("state audit decisions reference attributes that no longer exist:", file=sys.stderr)
        for key in stale:
            print(f"  {key} — delete the row from state_audit_decisions.json", file=sys.stderr)
        return 1
    print(f"state audit clean: {len(current)} modules match the allowlist, {len(recorded_decisions)} decisions current")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail when the scan differs from the allowlist")
    parser.add_argument("--write-allowlist", action="store_true", help="re-record the allowlist from the current tree")
    parser.add_argument("--print", action="store_true", help="print the document instead of writing it")
    args = parser.parse_args(argv)

    report = scan()
    if args.write_allowlist:
        write_allowlist(report)
        print(f"recorded {len(report)} modules in {ALLOWLIST.name}")
    if args.check:
        return check(report)

    markdown = render_markdown(report)
    if args.print:
        print(markdown)
        return 0
    DOC.parent.mkdir(parents=True, exist_ok=True)
    DOC.write_text(markdown, encoding="utf-8")
    counts = _totals(report)
    print(f"wrote {DOC}: {len(report)} stateful modules, {counts['must-persist']} must-persist attributes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
