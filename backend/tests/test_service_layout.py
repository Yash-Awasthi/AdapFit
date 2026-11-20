"""The service tree is grouped, and the flat paths are shims only (plan m3.2.3).

The regroup is only worth having if it stays done: without these assertions a new
service can land flat again and nobody notices until the next reader cannot find it.
"""

import importlib
from pathlib import Path

import pytest

from scripts.audit_service_state import SERVICES, SHIM_MARKER, service_files

GROUPS = sorted(
    p.name
    for p in SERVICES.iterdir()
    if p.is_dir() and p.name not in {"__pycache__", "agent"} and (p / "__init__.py").exists()
)


def test_the_five_groups_exist():
    assert GROUPS == ["ai", "clinical", "fitness", "platform", "social"]


def test_the_flat_tree_holds_no_implementation():
    flat = [p.name for p in SERVICES.glob("*.py") if p.name != "__init__.py"]
    offenders = [name for name in flat if SHIM_MARKER not in (SERVICES / name).read_text(encoding="utf-8")]
    assert offenders == [], "implementation left flat: " + ", ".join(offenders)
    assert len(flat) > 100, "shims were deleted without moving the imports"


def test_no_startup_constant_is_untested():
    """A module in no group and no shim would be invisible to every other check."""
    grouped = {p.stem for p in service_files()}
    flat = {p.stem for p in SERVICES.glob("*.py") if p.name != "__init__.py"}
    assert flat <= grouped, "shim without a grouped module: " + ", ".join(sorted(flat - grouped))


@pytest.mark.parametrize("group", GROUPS)
def test_every_group_module_imports(group: str):
    modules = sorted((SERVICES / group).glob("*.py"))
    assert modules, group
    for path in modules:
        if path.name == "__init__.py":
            continue
        importlib.import_module(f"app.services.{group}.{path.stem}")


def test_a_name_lives_in_exactly_one_group():
    owners: dict[str, list[str]] = {}
    for group in GROUPS:
        for path in (SERVICES / group).glob("*.py"):
            if path.name != "__init__.py":
                owners.setdefault(path.stem, []).append(group)
    shared = {name: groups for name, groups in owners.items() if len(groups) > 1}
    assert shared == {}


def test_shims_point_at_the_grouped_module():
    for path in SERVICES.glob("*.py"):
        if path.name == "__init__.py":
            continue
        source = path.read_text(encoding="utf-8")
        if SHIM_MARKER not in source:
            continue
        module = importlib.import_module(f"app.services.{path.stem}")
        assert module.__name__ != f"app.services.{path.stem}", path.stem
        assert Path(module.__file__).parent.name in GROUPS, (path.stem, module.__file__)
