#!/usr/bin/env python3
"""Record one sample response per screen group for the mobile contract check (plan m2.2.3).

The samples are produced from the live OpenAPI schema, not hand-typed: every required
field is present, enums use a real member, and dates/ids look like the real thing. The
backend test `tests/test_api_fixtures.py` then re-validates each sample against the same
schema, so this file cannot drift into fiction.

    python -m scripts.gen_api_fixtures          # write mobile/src/api/fixtures/
    python -m scripts.gen_api_fixtures --check   # exit 1 when stale
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

BACKEND = pathlib.Path(__file__).resolve().parent.parent
FIXTURE_DIR = BACKEND.parent / "mobile" / "src" / "api" / "fixtures"

# One representative response per screen group in the five-section IA. The path must
# exist in the contract; a renamed route fails here before it reaches a phone.
GROUPS: dict[str, str] = {
    "today": "GET /api/v1/recovery-logs/today",
    "body": "GET /api/v1/workouts",
    "mind": "GET /api/v1/mental-health",
    "care": "GET /api/v1/meal-plan/current",
    "community": "GET /api/v1/challenges",
    "coach": "GET /api/v1/memory/context/{user_id}",
    "auth": "GET /api/v1/users/{user_id}",
    "trends": "GET /api/v1/trends/acwr",
}

_STRINGS = {
    "date": "2026-01-15",
    "date-time": "2026-01-15T07:30:00Z",
    "time": "07:30:00",
    "email": "user@example.com",
    "uuid": "00000000-0000-4000-8000-000000000000",
    "uri": "https://example.com/",
}


def _resolve(spec: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    ref = schema.get("$ref")
    if not ref:
        return schema
    name = ref.rsplit("/", 1)[-1]
    return (spec.get("components") or {}).get("schemas", {}).get(name, {})


def _sample(spec: dict[str, Any], schema: dict[str, Any], depth: int = 0) -> Any:
    """One value that satisfies the schema. Required fields only, at every level."""
    schema = _resolve(spec, schema)
    if not schema or depth > 6:
        return None
    if "enum" in schema:
        return schema["enum"][0]
    for union in ("anyOf", "oneOf"):
        if union in schema:
            branches = [b for b in schema[union] if b.get("type") != "null"]
            return _sample(spec, branches[0] if branches else {}, depth + 1)
    kind = schema.get("type")
    if kind == "array":
        return [_sample(spec, schema.get("items") or {}, depth + 1)]
    if kind == "object" or "properties" in schema:
        props = schema.get("properties") or {}
        required = schema.get("required") or sorted(props)[:4]
        out: dict[str, Any] = {}
        for key in required:
            if key in props:
                out[key] = _sample(spec, props[key], depth + 1)
        return out
    if kind == "integer":
        return 1
    if kind == "number":
        return 1.0
    if kind == "boolean":
        return False
    if kind == "string":
        return _STRINGS.get(schema.get("format", ""), schema.get("title") or "example")
    return None


def build() -> dict[str, Any]:
    sys.path.insert(0, str(BACKEND))
    from app.main import app  # noqa: PLC0415 — importing the app boots every endpoint module

    spec = app.openapi()
    out: dict[str, Any] = {}
    for group, operation in GROUPS.items():
        method, path = operation.split(" ", 1)
        op = (spec.get("paths") or {}).get(path, {}).get(method.lower())
        if op is None:
            raise SystemExit(f"gen_api_fixtures: {group}: {operation} is not in the OpenAPI schema")
        ok = op.get("responses", {}).get("200") or op.get("responses", {}).get("201") or {}
        schema = ((ok.get("content") or {}).get("application/json") or {}).get("schema") or {}
        name = schema.get("$ref", "").rsplit("/", 1)[-1] or schema.get("type", "any")
        out[group] = {
            "group": group,
            "operations": {
                operation: {"__schema": name, "body": _sample(spec, schema)},
            },
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json", action="store_true", help="print instead of writing")
    args = parser.parse_args()

    fixtures = build()
    if args.json:
        print(json.dumps(fixtures, indent=2, ensure_ascii=False))
        return 0

    stale: list[str] = []
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    for group, payload in fixtures.items():
        path = FIXTURE_DIR / f"{group}.json"
        text = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(path.name)
            if not args.check:
                path.write_text(text, encoding="utf-8", newline="\n")

    if args.check:
        if stale:
            print(f"gen_api_fixtures: stale fixtures: {', '.join(stale)} — rerun the generator")
            return 1
        print(f"gen_api_fixtures: {len(fixtures)} fixtures up to date")
        return 0

    print(f"gen_api_fixtures: wrote {len(fixtures)} fixtures to {FIXTURE_DIR.name}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
