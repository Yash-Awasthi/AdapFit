"""One source of the numbers the docs quote.

Every count in `README.md` and `backend/docs/API.md` is read from here, so a
number in a doc cannot drift from the tree without `scripts/render_docs.py`
producing a diff. Deterministic by construction: no timestamps, sorted keys, so
`render_docs.py` output is byte-identical between runs on the same commit.

    uv run python -m scripts.repo_facts            # human readable
    uv run python -m scripts.repo_facts --json     # what render_docs.py consumes
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys
import tomllib
from typing import Any

BACKEND = pathlib.Path(__file__).resolve().parent.parent
REPO = BACKEND.parent
MOBILE = REPO / "mobile"

HTTP_METHODS = ("get", "post", "put", "patch", "delete", "options", "head")


def _pyproject() -> dict:
    return tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))


def _mobile_package() -> dict:
    return json.loads((MOBILE / "package.json").read_text(encoding="utf-8"))


def _app_json() -> dict:
    """The app manifest: the one place a release version is declared."""
    return json.loads((MOBILE / "app.json").read_text(encoding="utf-8"))["expo"]


def _count_py_files(directory: pathlib.Path) -> int:
    return sum(1 for path in directory.glob("*.py") if path.name != "__init__.py")


def _test_functions() -> tuple[int, int]:
    """(test files, test functions) by parsing, not by running the suite."""
    files = sorted((BACKEND / "tests").glob("test_*.py"))
    functions = 0
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover
            continue
        functions += sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
        )
    return len(files), functions


def _screens() -> int:
    """Screens the app renders: app-router files under (screens) and (tabs), minus layouts."""
    total = 0
    for group in ("(screens)", "(tabs)"):
        for path in (MOBILE / "app" / group).rglob("*.tsx"):
            if path.name.startswith("_"):
                continue
            total += 1
    return total


def _migrations() -> int:
    return len(sorted((BACKEND / "supabase" / "migrations").glob("*.sql")))


def _routes() -> dict[str, int]:
    from app.main import app

    openapi = app.openapi()
    paths = openapi.get("paths", {})
    operations = sum(
        1 for operations_for_path in paths.values() for method in operations_for_path if method in HTTP_METHODS
    )
    return {"paths": len(paths), "operations": operations}


def _locales() -> list[str]:
    from app.services.i18n import TRANSLATIONS

    return sorted(TRANSLATIONS)


def _mobile_dependency(package: dict, name: str) -> str:
    for section in ("dependencies", "devDependencies"):
        value = package.get(section, {}).get(name)
        if value:
            return str(value)
    return "unknown"


def collect() -> dict[str, Any]:
    """Every number the docs are allowed to quote."""
    pyproject = _pyproject()
    package = _mobile_package()
    expo = _app_json()
    test_files, test_functions = _test_functions()
    requires_python = pyproject["project"].get("requires-python", "")
    python_floor = re.search(r"(\d+\.\d+)", requires_python)
    react_native = _mobile_dependency(package, "react-native")

    return {
        "backend": {
            "name": pyproject["project"]["name"],
            "version": pyproject["project"]["version"],
            "python_requires": requires_python,
            "python_floor": python_floor.group(1) if python_floor else "unknown",
            "ruff_target": pyproject.get("tool", {}).get("ruff", {}).get("target-version", "unknown"),
        },
        "mobile": {
            # From app.json, not package.json: the manifest is what ships.
            "version": expo["version"],
            "version_code": expo.get("android", {}).get("versionCode"),
            "package_version": package["version"],
            "expo": _mobile_dependency(package, "expo").lstrip("^~"),
            "react_native": react_native.lstrip("^~"),
        },
        "code": {
            "endpoint_modules": _count_py_files(BACKEND / "app" / "api" / "v1" / "endpoints"),
            "services": _count_py_files(BACKEND / "app" / "services"),
            "test_files": test_files,
            "test_functions": test_functions,
            "screens": _screens(),
            "migrations": _migrations(),
            "locales": _locales(),
        },
        "api": _routes(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="machine readable output")
    args = parser.parse_args(argv)

    facts = collect()
    if args.json:
        json.dump(facts, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    else:
        print(
            f"{facts['backend']['name']} {facts['backend']['version']}"
            f"  (python {facts['backend']['python_requires']}, ruff target {facts['backend']['ruff_target']})"
        )
        print(
            f"mobile {facts['mobile']['version']}  expo {facts['mobile']['expo']}  react-native {facts['mobile']['react_native']}"
        )
        print(f"api: {facts['api']['operations']} operations on {facts['api']['paths']} paths")
        for key, value in facts["code"].items():
            print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
