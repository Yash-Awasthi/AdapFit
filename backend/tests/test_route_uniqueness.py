"""No two endpoint modules may claim the same METHOD + path.

Four prefixes are shared in `ROUTE_MAP` (`/challenges`, `/chat`, `/wearable`,
`/workouts`) — a REST module and a WebSocket module, or a REST module and the
auto-scale module. Sharing a prefix is fine; sharing a final METHOD + path is
not, because then the answer depends on which module the filesystem lists first.
Registration now refuses to start on an overlap, and this file proves the live
route table has none and that the refusal actually fires.
"""

from __future__ import annotations

import importlib
from collections import Counter

import pytest
from fastapi import APIRouter, FastAPI

from app.core.registry import ROUTE_MAP, RouteCollision, _claim_routes, register_endpoints, route_claims
from app.main import app

# Prefixes two modules share, and why that is safe (distinct paths underneath).
SHARED_PREFIXES = {
    "/challenges": "fitness_challenges serves REST, challenges_ws serves /challenges/ws/challenges/{id}",
    "/chat": "chat serves REST, ws_chat serves the /chat/ws/{user_id} socket",
    "/wearable": "wearos serves /wearable/sync, wearable_api serves the importers",
    "/workouts": "workouts serves the plan, auto_scale serves /workouts/auto-scale and /substitutions",
}


def test_no_method_and_path_is_served_twice():
    claims = route_claims(app)
    duplicates = [key for key, count in Counter(claims.keys()).items() if count > 1]
    assert duplicates == [], f"two handlers answer {duplicates}"


def test_registry_claims_match_the_live_route_table():
    fresh = FastAPI()
    summary = register_endpoints(fresh)
    assert summary["errors"] == 0, summary["failures"]

    from_registry = set(summary["claims"])
    from_routes = set(route_claims(fresh))

    # The registry's own model of every route must equal what FastAPI actually
    # serves, or the collision check above would be checking a fiction.
    assert from_registry == from_routes, sorted(from_registry ^ from_routes)[:10]


def test_the_shared_prefixes_are_the_known_four_and_documented():
    for prefix in SHARED_PREFIXES:
        owners = [module for module, (declared, _tags) in ROUTE_MAP.items() if declared == prefix]
        assert len(owners) == 2, f"{prefix} is expected to have two owners, found {owners}"

    sharing = {
        prefix for prefix, count in Counter(declared for declared, _tags in ROUTE_MAP.values()).items() if count > 1
    }
    assert sharing == set(SHARED_PREFIXES), (
        f"prefix sharing changed: {sorted(sharing)}. Give the new module its own prefix, "
        "or add it here with the reason its paths cannot overlap."
    )


def _router(*routes: tuple[str, str]) -> APIRouter:
    """A router whose own paths are relative, like every module here declares them."""
    router = APIRouter()
    for method, path in routes:
        router.add_api_route(path, lambda: None, methods=[method])
    return router


def test_a_duplicate_route_raises_with_both_owners_named():
    claims: dict = {}
    _claim_routes(claims, "first_module", _router(("GET", "")), "/api/v1/chat")

    with pytest.raises(RouteCollision) as exc:
        _claim_routes(claims, "second_module", _router(("GET", "")), "/api/v1/chat")

    message = str(exc.value)
    assert "first_module" in message and "second_module" in message
    assert "GET /api/v1/chat" in message


def test_the_same_path_with_a_different_method_is_allowed():
    claims: dict = {}
    _claim_routes(claims, "rest_module", _router(("GET", "")), "/api/v1/workouts")
    _claim_routes(claims, "other_module", _router(("POST", "")), "/api/v1/workouts")

    assert set(claims) == {("/api/v1/workouts", "GET"), ("/api/v1/workouts", "POST")}


def test_a_route_declared_at_slash_keeps_its_slash():
    claims: dict = {}
    _claim_routes(claims, "habit_coach_api", _router(("GET", "/")), "/api/v1/habits")

    assert set(claims) == {("/api/v1/habits/", "GET")}


def test_registration_aborts_instead_of_logging_a_collision(monkeypatch):
    """A collision must escape `register_endpoints`, not land in its error counter."""
    from app.api.v1.endpoints import diet_logging

    real_import = importlib.import_module

    def fake_iter_modules(_paths):
        return [(None, "diet_logging", False), ("prefix", "diet_logging_again", False)]

    def fake_import(name):
        if name.endswith("diet_logging_again"):
            impostor = type("Impostor", (), {})()
            impostor.router = _router(("POST", "/log"))  # diet_logging already serves POST /diet/log
            return impostor
        if name.endswith("diet_logging"):
            return diet_logging
        return real_import(name)

    monkeypatch.setitem(ROUTE_MAP, "diet_logging_again", ("/diet", ["Diet Logging"]))
    monkeypatch.setattr("app.core.registry.pkgutil.iter_modules", fake_iter_modules)
    monkeypatch.setattr("app.core.registry.importlib.import_module", fake_import)

    with pytest.raises(RouteCollision):
        register_endpoints(FastAPI())
