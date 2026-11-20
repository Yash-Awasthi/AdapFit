"""Every list endpoint has an upper bound on `limit` (plan m3.3.1).

An unbounded `limit` lets one request ask for the whole table: a slow query, a
huge payload, and a cheap way to exhaust a free instance. The OpenAPI schema is
the authority here, so a new endpoint that forgets `le=` fails this test instead
of shipping.
"""

from __future__ import annotations

from app.main import app

MAX_PAGE = 200


def _limit_params() -> list[tuple[str, str, dict]]:
    found = []
    schema = app.openapi()
    for path, operations in schema.get("paths", {}).items():
        for method, operation in operations.items():
            for param in operation.get("parameters", []):
                if param.get("name") == "limit" and param.get("in") == "query":
                    found.append((method.upper(), path, param.get("schema", {})))
    return found


def test_every_limit_parameter_has_a_maximum():
    unbounded = [f"{m} {p}" for m, p, s in _limit_params() if "maximum" not in s]
    assert unbounded == [], "limit without le=:\n  " + "\n  ".join(unbounded)


def test_no_limit_parameter_allows_more_than_the_page_cap():
    too_large = [f"{m} {p} allows {s['maximum']}" for m, p, s in _limit_params() if s.get("maximum", 0) > MAX_PAGE]
    assert too_large == [], "\n  ".join(too_large)


def test_the_scan_finds_the_endpoints_it_is_meant_to_police():
    assert len(_limit_params()) > 30, "the OpenAPI scan stopped seeing list endpoints"
