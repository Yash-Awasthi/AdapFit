"""The public API contract as a diffable snapshot.

`app.openapi()` is 1.1 MB and mostly descriptions, so the snapshot keeps what a
client can break on: every METHOD + path, its required request fields, and its
response model name. A removed path, a newly required field or a renamed schema
shows up as one line in the diff.

    uv run python -m scripts.openapi_contract --write   # after an intended change
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

BACKEND = pathlib.Path(__file__).resolve().parent.parent
SNAPSHOT = BACKEND / "tests" / "snapshots" / "openapi_contract.json"
HTTP_METHODS = ("get", "post", "put", "patch", "delete")


def _ref_name(schema: dict) -> str:
    ref = schema.get("$ref")
    if ref:
        return ref.rsplit("/", 1)[-1]
    if schema.get("type") == "array":
        return f"list[{_ref_name(schema.get('items') or {})}]"
    return schema.get("type", "any")


def contract() -> dict[str, Any]:
    from app.main import app

    spec = app.openapi()
    routes: dict[str, Any] = {}
    for path in sorted(spec.get("paths", {})):
        for method, operation in spec["paths"][path].items():
            if method not in HTTP_METHODS:
                continue
            body = (operation.get("requestBody") or {}).get("content") or {}
            body_schema = (body.get("application/json") or {}).get("schema") or {}
            required = sorted(body_schema.get("required") or [])
            responses = operation.get("responses") or {}
            ok = responses.get("200") or responses.get("201") or {}
            ok_schema = ((ok.get("content") or {}).get("application/json") or {}).get("schema") or {}
            routes[f"{method.upper()} {path}"] = {
                "required_body_fields": required,
                "response": _ref_name(ok_schema),
            }
    return {"operations": len(routes), "routes": routes}


def load() -> dict[str, Any]:
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def differences(current: dict[str, Any], recorded: dict[str, Any]) -> list[str]:
    """Human-readable contract breaks: removed routes and newly required fields."""
    breaks: list[str] = []
    now, before = current["routes"], recorded["routes"]
    for route in sorted(set(before) - set(now)):
        breaks.append(f"removed: {route}")
    for route in sorted(set(now) - set(before)):
        breaks.append(f"added: {route}")
    for route in sorted(set(now) & set(before)):
        old_required = set(before[route]["required_body_fields"])
        new_required = set(now[route]["required_body_fields"])
        for field in sorted(new_required - old_required):
            breaks.append(f"newly required: {route} field {field!r}")
        if before[route]["response"] != now[route]["response"]:
            breaks.append(f"response model: {route} {before[route]['response']} -> {now[route]['response']}")
    return breaks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="record the current contract")
    args = parser.parse_args(argv)

    current = contract()
    if args.write:
        SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
        SNAPSHOT.write_text(json.dumps(current, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {SNAPSHOT.relative_to(BACKEND)} ({current['operations']} operations)")
        return 0

    if not SNAPSHOT.exists():
        print("no snapshot: run uv run python -m scripts.openapi_contract --write")
        return 1
    breaks = differences(current, load())
    if breaks:
        print("\n".join(breaks))
        return 1
    print(f"contract unchanged ({current['operations']} operations)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
