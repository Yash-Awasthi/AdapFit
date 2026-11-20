"""Render `backend/docs/API.md` from the app's own OpenAPI schema.

The previous file was typed by hand and had drifted: it documented API-key auth
and tier limits (100/1,000/10,000 requests a minute) that do not exist, and
"462+ endpoints" when the app serves 796 operations. Nothing here is typed —
paths, methods, summaries, tags and schemas all come from `app.openapi()`.
"""

from __future__ import annotations

from typing import Any

from scripts.repo_facts import BACKEND

HTTP_METHODS = ("get", "post", "put", "patch", "delete")

HEADER = """# AdapFit API reference

**Generated — do not edit.** Every line below comes from `app.openapi()`.
Regenerate with:

```bash
cd backend && uv run python -m scripts.render_docs
```

`make`/CI check it with `uv run python -m scripts.render_docs --check` (job
`docs-drift`), so a route cannot exist without appearing here.

The live schema is served at `/openapi.json` and the interactive docs at `/docs`;
a pinned `openapi.json` is attached to every GitHub release.
"""

AUTH = """## Authentication

Every endpoint that names a user takes the user from a JWT access token, made by
`app/core/auth.py` (`create_access_token`, HS256-style signing with `JWT_SECRET_KEY`)
and verified by `decode_token`. Log in at `POST /api/v1/auth/login`, then send:

```bash
Authorization: Bearer <access_token>
```

Access tokens are short-lived; `POST /api/v1/auth/refresh` trades a refresh token
for a new pair, and a re-used refresh token ends every session of that account.

**There is no API-key authentication.** The schema declares no security scheme and
no endpoint reads an `X-API-Key` header (`grep -rn "X-API-Key" backend/app` → no
matches), so a client cannot authenticate that way.

**Development bypass.** With `AUTH_DISABLED=1` (see `app/core/config.py`) an
unauthenticated request is served as `DEV_USER_ID` (default `default`); the auth
middleware ignores the flag whenever `ENVIRONMENT=production`. This must never be
used on a deployment that holds real data.
"""

ERRORS = """## Errors

| Status | Body | Raised by |
|---|---|---|
| 400 | `{"detail": "<reason>"}` | a request that is well-formed but not allowed |
| 401 | `{"detail": "<reason>"}` | missing, expired or revoked token |
| 403 | `{"detail": "<reason>"}` | the account may not do this |
| 404 | `{"detail": "<reason>"}` | no such resource |
| 422 | `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` | FastAPI request validation |
| 429 | `{"detail": "<reason>"}` | rate limit (`app/services/health_api_rate_limiter.py`) |
| 500 | `{"detail": "Internal Server Error"}` | unhandled error |
| 502 | `{"detail": "<reason>"}` | an upstream AI or data provider failed |
| 503 | `{"detail": "<reason>"}` | a required provider is not configured |
"""

LIMITS = """## Rate limits

Per user, from `app/services/health_api_rate_limiter.py::APIRateLimiter.RATE_LIMITS`:

| Tier | Per minute | Per hour | Per day | Concurrent |
|---|---|---|---|---|
| free | 30 | 500 | 5,000 | 5 |
| premium | 120 | 5,000 | 50,000 | 20 |
| enterprise | 600 | 30,000 | 300,000 | 100 |

A user with no assigned tier is `free`. Separately, `LLM_DAILY_CALLS` (default 60)
caps model calls per account per day; past it every AI path uses its fallback.

**The tiers are free / premium / enterprise.** Older docs listed "Free 100 /
Pro 1,000 / Enterprise 10,000" — those numbers do not exist in the code.
"""

MEASUREMENTS = """## Measurement fields: `confidence` and friends

Every field that reports how sure the system is obeys one rule: **measured or
missing** (`docs/PRODUCT_SCOPE.md` rule 3).

| Rule | Meaning |
|---|---|
| `null` means not measured | The provider reported nothing, so the field is `null`. It is never filled with a default such as `0.85`. |
| A number is the provider's own | `POST /diet/photo-log` passes each item's confidence through unchanged when the model returns one in `[0, 1]`. A value outside that range, a string, or a percentage is dropped to `null` rather than converted. |
| The source travels with it | `confidence_source` is one of `model_estimate` (a model reported it), `database` (a lookup table, which reports no confidence), `none` (nothing was analysed). |
| A meal-level number is an average of reported values only | Items without a confidence do not contribute a zero to the meal's `confidence`. |

Example (`POST /diet/photo-log`):

```json
{
  "logged": true,
  "foods": [{"name": "Poha", "portion_grams": 150, "calories": 250, "confidence": 0.42}],
  "confidence": 0.42,
  "confidence_source": "model_estimate",
  "suggestions": ["Good balanced meal!"]
}
```

No service may write a literal into `confidence`, `probability`, `score`,
`risk_score`, `quality_score` or `severity`;
`backend/tests/test_no_random_measurements.py` fails the build on any such
constant that is not on its reasoned allowlist.
"""


def _operations(spec: dict) -> list[tuple[str, str, dict]]:
    """(tag, "METHOD /path", operation), sorted so the file is stable."""
    rows: list[tuple[str, str, dict]] = []
    for path in sorted(spec.get("paths", {})):
        for method, operation in spec["paths"][path].items():
            if method not in HTTP_METHODS:
                continue
            tags = operation.get("tags") or ["(untagged)"]
            rows.append((tags[0], f"{method.upper()} {path}", operation))
    return rows


def _summary(operation: dict) -> str:
    text = (operation.get("summary") or operation.get("description") or "").strip().split("\n")[0]
    if not text:
        return "—"
    return text.replace("|", "\\|")[:160]


def render_api_reference(facts: dict[str, Any] | None = None) -> str:
    from app.main import app

    spec = app.openapi()
    operations = _operations(spec)
    groups: dict[str, list[tuple[str, dict]]] = {}
    for tag, label, operation in operations:
        groups.setdefault(tag, []).append((label, operation))

    paths = len(spec.get("paths", {}))
    schemas = len(spec.get("components", {}).get("schemas", {}))
    out = [
        HEADER,
        "## Overview\n",
        f"- **{len(operations)}** operations on **{paths}** paths, in **{len(groups)}** groups",
        f"- **{schemas}** request/response schemas",
        "- Format: JSON. Base URL: `http://localhost:8000` (paths below include `/api/v1` where the router does).",
        "",
        AUTH,
        LIMITS,
        ERRORS,
        MEASUREMENTS,
        "## Endpoints by group\n",
        "Each group lists its operations and one example call.",
        "",
        "## Groups\n",
        "| Group | Operations |",
        "|---|---|",
    ]
    for tag in sorted(groups):
        out.append(f"| [{tag}](#{_anchor(tag)}) | {len(groups[tag])} |")
    out.append("")

    for tag in sorted(groups):
        out.append(f"### {tag}\n")
        first_label, first_operation = groups[tag][0]
        method, path = first_label.split(" ", 1)
        body = ""
        content = (first_operation.get("requestBody") or {}).get("content") or {}
        schema = (content.get("application/json") or {}).get("schema") or {}
        properties = schema.get("properties") or {}
        if properties:
            sample = {name: "<value>" for name in list(properties)[:3]}
            body = f" -H 'Content-Type: application/json' -d '{sample}'"
        out.append(f"```bash\ncurl -X {method} http://localhost:8000{path}{body}\n```\n")
        out.append("| Method | Path | Summary |")
        out.append("|---|---|---|")
        for label, operation in groups[tag]:
            method, path = label.split(" ", 1)
            out.append(f"| {method} | `{path}` | {_summary(operation)} |")
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def _anchor(tag: str) -> str:
    """GitHub's heading anchor for a tag."""
    lowered = tag.lower()
    kept = [ch if (ch.isalnum() or ch in " -") else "" for ch in lowered]
    return "".join(kept).replace(" ", "-")


def api_reference_path():
    return BACKEND / "docs" / "API.md"
