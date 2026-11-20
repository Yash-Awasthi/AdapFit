"""The public API contract may not change by accident.

`scripts/openapi_contract.py` records every METHOD + path the app serves with its
required body fields and response model; this test fails when the live app
differs from `tests/snapshots/openapi_contract.json`. An intended change is made
by running `uv run python -m scripts.openapi_contract --write` in the same PR,
which puts the whole contract change in front of a reviewer.
"""

from __future__ import annotations

from scripts.openapi_contract import contract, differences, load

# Prefixes that were once auto-generated from a filename and are now declared in
# ROUTE_MAP, so a rename cannot move a shipped URL.
DECLARED_PREFIXES = {
    "auth_api": "/auth",
    "client_errors": "/client-errors",
    "modules_health_api": "/modules-health",
    "openapi_schemas": "/openapi-schemas",
}


def test_the_api_contract_matches_its_snapshot():
    breaks = differences(contract(), load())
    assert breaks == [], (
        "the public API changed:\n  "
        + "\n  ".join(breaks)
        + "\n\nIf this is intended, run: uv run python -m scripts.openapi_contract --write"
    )


def test_the_snapshot_covers_every_operation():
    snapshot = load()
    assert snapshot["operations"] == len(snapshot["routes"])
    assert snapshot["operations"] >= 700, "the snapshot looks truncated"
    assert "GET /api/v1/diet/daily" in snapshot["routes"]


def test_previously_auto_named_modules_have_declared_prefixes():
    from app.core.registry import ROUTE_MAP

    for module, prefix in DECLARED_PREFIXES.items():
        assert module in ROUTE_MAP, f"{module} fell back to a generated prefix"
        assert ROUTE_MAP[module][0] == prefix, f"{module} moved to {ROUTE_MAP[module][0]}"
