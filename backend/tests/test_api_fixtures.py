"""The mobile contract fixtures must be true statements about the API (plan m2.2.3).

`mobile/src/api/fixtures/*.json` are sample responses the TypeScript contract check
parses. They are generated from the OpenAPI schema, so the risk is not a typo — it is
that the generator starts emitting a shape the API never returns. This test walks the
same schema and asserts every required field is present with the declared type, so a
fixture that drifts is a red build here rather than a broken screen on a phone.
"""

import json
import pathlib

import pytest

BACKEND = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = BACKEND.parent / "mobile" / "src" / "api" / "fixtures"
GENERATED_TS = BACKEND.parent / "mobile" / "src" / "api" / "types.gen.ts"
SNAPSHOT = BACKEND / "tests" / "snapshots" / "openapi_contract.json"

# The five-section IA plus the three surfaces that are not in a section.
REQUIRED_GROUPS = {"today", "body", "mind", "care", "community", "coach", "auth", "trends"}

_JSON_TYPES = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
}


def _spec():
    from app.main import app

    return app.openapi()


def _schema(spec, schema):
    ref = schema.get("$ref")
    if not ref:
        return schema
    return (spec.get("components") or {}).get("schemas", {}).get(ref.rsplit("/", 1)[-1], {})


def _assert_matches(spec, value, schema, where):
    schema = _schema(spec, schema)
    if not schema:
        return
    for union in ("anyOf", "oneOf"):
        if union in schema:
            branches = [b for b in schema[union] if b.get("type") != "null"]
            if value is None:
                return
            _assert_matches(spec, value, branches[0], where)
            return
    kind = schema.get("type")
    if kind in _JSON_TYPES:
        assert isinstance(value, _JSON_TYPES[kind]), f"{where}: expected {kind}, got {type(value).__name__}"
    if kind == "integer":
        assert value == int(value), f"{where}: expected an integer"
    if kind == "array":
        for index, item in enumerate(value):
            _assert_matches(spec, item, schema.get("items") or {}, f"{where}[{index}]")
    if kind == "object" or "properties" in schema:
        properties = schema.get("properties") or {}
        for key in schema.get("required") or []:
            assert key in value, f"{where}.{key}: required field is missing"
        for key, prop in properties.items():
            if key in value:
                _assert_matches(spec, value[key], prop, f"{where}.{key}")


def _fixtures() -> list[dict]:
    files = sorted(FIXTURES.glob("*.json"))
    assert files, "no fixtures — run `python -m scripts.gen_api_fixtures`"
    return [json.loads(path.read_text(encoding="utf-8")) for path in files]


def test_every_ia_section_and_surface_has_a_fixture():
    groups = {fixture["group"] for fixture in _fixtures()}
    assert groups == REQUIRED_GROUPS


@pytest.mark.parametrize("fixture", _fixtures(), ids=lambda f: f["group"])
def test_each_recorded_response_satisfies_the_live_schema(fixture):
    spec = _spec()
    for operation, recorded in fixture["operations"].items():
        method, path = operation.split(" ", 1)
        op = spec["paths"].get(path, {}).get(method.lower())
        assert op is not None, f"{operation} is not in the OpenAPI schema any more"
        response = op.get("responses", {}).get("200") or op.get("responses", {}).get("201") or {}
        schema = ((response.get("content") or {}).get("application/json") or {}).get("schema") or {}
        _assert_matches(spec, recorded["body"], schema, f"{fixture['group']} {operation}")
        # Same rule the generator uses: the response model's name, or the JSON type
        # when the endpoint answers with a bare array/scalar (`"any"` for no schema).
        expected = (schema.get("$ref") or "").rsplit("/", 1)[-1] or schema.get("type", "any")
        assert recorded["__schema"] == expected


def test_every_fixture_operation_is_in_the_frozen_contract():
    contract = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    for fixture in _fixtures():
        for operation in fixture["operations"]:
            assert operation in contract["routes"], f"{operation} missing from the contract snapshot"


def test_the_mobile_contract_check_has_the_schemas_it_needs():
    generated = GENERATED_TS.read_text(encoding="utf-8")
    assert "export const SCHEMA_SHAPE" in generated, "regenerate types.gen.ts from gen_ts_types"
    for fixture in _fixtures():
        for recorded in fixture["operations"].values():
            name = recorded["__schema"]
            if name in {"any", "array", "string", "integer", "number", "boolean", "object"}:
                continue  # a bare array/scalar response has no component schema
            assert f"  {json.dumps(name)}: true," in generated, f"{name} is not in types.gen.ts"
