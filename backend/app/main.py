"""
AdapFit — AI-Powered Adaptive Fitness & Recovery Engine

Entry point. Endpoint routers are auto-discovered by app/core/registry.py.
Add a new endpoint: drop a file in app/api/v1/endpoints/, export `router`.
"""

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.compression import CompressionMiddleware
from app.core.config import settings
from app.core.error_handlers import ErrorHandlingMiddleware
from app.core.logging_config import get_logger, setup_logging
from app.core.metrics import MetricsMiddleware
from app.core.validation import ValidationMiddleware
from app.middleware.auth import AuthMiddleware
from app.middleware.security import (
    InputSanitizationMiddleware,
    RequestIdMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
)

setup_logging()
logger = get_logger("adapfit.main")


def scrub_error_report(event, hint):
    # Health data must not leave in error reports: keep method and path, drop query, headers and body.
    if req := event.get("request"):
        event["request"] = {"method": req.get("method"), "url": req.get("url")}
    return event


if os.getenv("SENTRY_DSN"):
    import sentry_sdk

    sentry_sdk.init(
        dsn=os.environ["SENTRY_DSN"],
        environment=settings.ENVIRONMENT,
        release=settings.VERSION,
        send_default_pii=False,
        max_request_body_size="never",
        traces_sample_rate=0.0,
        before_send=scrub_error_report,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AdapFit starting up...")
    # ── Startup config validation ─────────────────────────────────────────
    # Fails fast in production if critical settings (JWT, DB, LLM keys) are
    # missing or insecure. In dev, logs warnings but continues.
    try:
        from app.core.startup_checks import run_startup_checks

        run_startup_checks()
    except SystemExit:
        raise  # production fail-fast
    except Exception as e:
        logger.warning(f"Startup checks failed to run: {e}")
    # Printed, not computed on demand: the effective quota drifted between code (60)
    # and the Render env (10) with nothing in the log to show it (plan m2.6.3).
    logger.info(_effective_llm_quota_line())
    # ── Load accounts ─────────────────────────────────────────────────────
    # A failure here means nobody can log in, so it stops startup rather than
    # leaving the API up and answering every login with "invalid credentials".
    from app.core.auth import user_manager

    logger.info("Accounts: %d", len(await user_manager.all_users()))
    # ── Feature data ──────────────────────────────────────────────────────
    # Rows load on demand; from here on the process follows what other workers write.
    from app.core import durable

    await durable.start()
    # Seals rows written before encryption or under a retired key, so a deploy or key change needs no manual call.
    logger.info("Feature state rows resealed: %d", await durable.reseal_all())
    # ── Initialize services ───────────────────────────────────────────────
    try:
        from app.services.exercise_service import exercise_service
        from app.services.vector_store import vector_store

        vector_store.initialize([ex.model_dump() for ex in exercise_service.get_all()])
        logger.info("Vector store initialized")
    except Exception as e:
        logger.warning(f"Vector store init failed: {e}")
    sweeper = asyncio.create_task(_erase_due_accounts())
    yield
    sweeper.cancel()
    await durable.flush()
    durable.close()
    logger.info("AdapFit shutting down")


def _effective_llm_quota_line() -> str:
    """The per-account daily model-call cap this process will actually enforce."""
    from app.core.llm_quota import DAILY_CALLS

    return (
        f"LLM_DAILY_CALLS={DAILY_CALLS} effective (env LLM_DAILY_CALLS; "
        f"source: {'environment' if _os.getenv('LLM_DAILY_CALLS') else 'default'})"
    )


async def _erase_due_accounts():
    """Accounts whose deletion grace period has passed are erased within a minute."""
    from app.core import audit, durable, privacy, retention

    while True:
        try:
            if await privacy.run_due_deletions():
                await durable.flush()
            await audit.purge_expired()
            retention.enforce_all()
        except Exception:
            logger.exception("Scheduled account erasure failed")
        await asyncio.sleep(60)


import os as _os

_is_prod = _os.getenv("ENVIRONMENT", "development") == "production"

# Production publishes no API map: docs, schema and the static admin pages are development tools.
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AdapFit: AI-Powered Adaptive Fitness & Recovery Engine",
    openapi_url=None if _is_prod else f"{settings.API_V1_STR}/openapi.json",
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    lifespan=lifespan,
)

# CORS. The mobile app sends no Origin; this only matters to browsers.
if _is_prod:
    ALLOWED_ORIGINS = [o.strip() for o in _os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
else:
    ALLOWED_ORIGINS = [
        "http://localhost:3000",
        "http://localhost:8081",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8081",
    ]

# Middleware stack
app.add_middleware(ValidationMiddleware)
app.add_middleware(MetricsMiddleware)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(CompressionMiddleware)
# Imported at module scope on purpose: a failure here must stop startup, not
# leave the app serving without authentication or security headers.
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(InputSanitizationMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(AuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Outermost on purpose: even a response produced by an error handler carries the id
# that appears in the log line for the same request.
app.add_middleware(RequestIdMiddleware)


# Request ID middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    from app.core.logging_config import set_correlation_id
    from app.middleware.security import RequestIdMiddleware

    # The header is client input and ends up in logs and Sentry: only a short,
    # printable id is echoed; anything else is replaced (plan m2.5.3).
    request_id = RequestIdMiddleware.resolve(request.headers.get("X-Request-ID", ""))
    set_correlation_id(request_id)
    request.state.request_id = request_id
    from app.core import durable

    await durable.sync()
    response = await call_next(request)
    await durable.flush()
    response.headers["X-Request-ID"] = request_id
    response.headers["X-API-Version"] = settings.VERSION
    return response


# Prometheus metrics at root level
from app.api.v1.endpoints.metrics import router as metrics_router

app.include_router(metrics_router, prefix="/metrics", tags=["Observability"])


# Static files
static_dir = Path(__file__).parent / "static"
if static_dir.exists() and not _is_prod:
    from fastapi.staticfiles import StaticFiles

    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

web_dir = Path(__file__).parent.parent.parent / "web"
if web_dir.exists() and not _is_prod:
    from fastapi.staticfiles import StaticFiles

    app.mount("/admin", StaticFiles(directory=str(web_dir), html=True), name="admin")


# ─── Auto-discover and register all endpoint routers ───
from app.core.registry import register_endpoints

_registration = register_endpoints(app)
logger.info(
    "Registered %d endpoint modules (%d skipped, %d failed)",
    _registration["registered"],
    _registration["skipped"],
    _registration["errors"],
)
if _registration["errors"]:
    # Serving a partial API is worse than not starting: the missing routes
    # return 404 and look like a client bug rather than a broken deploy.
    _broken = ", ".join(f"{name} ({reason})" for name, reason in _registration["failures"])
    if settings.ENVIRONMENT.lower() == "production":
        raise RuntimeError(f"Endpoint modules failed to register: {_broken}")
    logger.error("Endpoint modules failed to register: %s", _broken)

# Added after registration so the middleware can read the finished route table
# and learn which paths carry a {user_id} segment.
from app.middleware.identity import IdentityMiddleware

app.add_middleware(IdentityMiddleware, fastapi_app=app)
if settings.RATE_LIMITING_ENABLED:
    from app.core.rate_limiter import RateLimitMiddleware

    app.add_middleware(RateLimitMiddleware)


# ─── Root endpoints ───


@app.get("/")
async def root():
    return {"app": settings.PROJECT_NAME, "version": settings.VERSION, "status": "healthy", "docs": "/docs"}


@app.get("/health")
async def health(request: Request):
    # Record counts stay out: this route is public. Admins read them at /api/v1/admin/stats.
    services = {}
    for name, getter in [
        ("ml_engine", lambda: __import__("app.services.ml_engine", fromlist=["ml_engine"]).ml_engine.get_status()),
        (
            "nlp_pipeline",
            lambda: __import__("app.services.nlp_pipeline", fromlist=["nlp_pipeline"]).nlp_pipeline.get_status(),
        ),
        (
            "vector_store",
            lambda: __import__("app.services.vector_store", fromlist=["vector_store"]).vector_store.get_status(),
        ),
    ]:
        try:
            services[name] = getter()
        except Exception:
            services[name] = {"status": "unavailable"}
    return {"status": "healthy", "version": settings.VERSION, "services": services}


@app.get("/health/live")
async def health_live():
    """Liveness: the process is up and serving. Never touches the database or a key."""
    return {"status": "live"}


async def _database_check() -> tuple[str, str]:
    """(db status, migration head) for the readiness probe.

    Split out so a test can force an unreachable database without pretending to the
    rest of the app that a real one is configured.
    """
    from app.core.config import settings as _settings

    if not _settings.DATABASE_URL:
        return "not_configured", "not_configured"
    try:
        from app.core import db as _db

        if not await _db.health_check():
            return "error", "unknown"
        return "ok", await _migration_head(_db)
    except Exception:
        return "error", "unknown"


async def _readiness() -> tuple[bool, dict[str, str]]:
    """DB reachable, migrations at head, and the encryption keyring loaded.

    A deployment that fails any of these can accept a request and lose the write,
    so it is not ready and the load balancer must stop sending traffic.
    """
    checks: dict[str, str] = {}

    try:
        checks["db"], checks["migration_head"] = await _database_check()
    except Exception:
        checks["db"], checks["migration_head"] = "error", "unknown"

    try:
        from app.core.crypto import active_key_id

        checks["key_ring"] = "ok" if active_key_id() else "error"
    except Exception:
        checks["key_ring"] = "error"

    # A database that is not configured is the documented single-process dev mode,
    # not a failure. Behind the head or a missing key is a failure everywhere.
    ready = (
        checks.get("db") in ("ok", "not_configured")
        and checks.get("migration_head") != "behind"
        and checks.get("migration_head") != "unknown"
        and checks.get("key_ring") == "ok"
    )
    return ready, checks


# Read once at import: an async readiness probe must not walk the filesystem.
_MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "supabase" / "migrations"
_LOCAL_MIGRATIONS = sorted(_MIGRATIONS_DIR.glob("*.sql"))


async def _migration_head(db_module) -> str:
    """Compare the newest local migration with the last row in `schema_migrations`."""
    local = _LOCAL_MIGRATIONS
    if not local:
        return "unknown"
    newest = local[-1].name
    try:
        pool = await db_module.get_pool()
        assert pool is not None
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT filename FROM schema_migrations ORDER BY filename DESC LIMIT 1")
    except Exception:
        return "unknown"
    applied = row["filename"] if row else None
    if applied == newest:
        return "ok"
    if applied and applied < newest:
        return "behind"
    return "unknown"


@app.get("/health/ready")
async def health_ready():
    ready, checks = await _readiness()
    if not ready:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=503, content={"status": "not_ready", "checks": checks})
    return {"status": "ready", "checks": checks}


@app.get("/ready")
async def ready():
    """Alias kept for the existing uptime monitor; /health/ready is the documented name."""
    return await health_ready()


@app.post("/seed-demo")
async def seed_demo():
    # Demo data must never reach a real account.
    if settings.ENVIRONMENT == "production":
        raise HTTPException(status_code=404, detail="Not found")
    from app.core.seed_demo import seed_all
    from app.core.storage import storage

    results = seed_all("demo_user", storage)
    return {"status": "seeded", "data": results}


@app.get("/dashboard", include_in_schema=False)
async def dashboard():
    from fastapi.responses import FileResponse

    if _is_prod:
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(str(Path(__file__).parent / "static" / "index.html"))


# ─── WebSocket endpoints ───


@app.websocket("/ws/bpm/{user_id}")
async def bpm_websocket(websocket: WebSocket, user_id: str):
    import json

    from app.core.dependencies import authenticate_websocket
    from app.services.camera_vitals import camera_vitals_service

    user = await authenticate_websocket(websocket, expected_user_id=user_id)
    if user is None:
        return
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "start":
                result = camera_vitals_service.start_measurement()
                await websocket.send_json({"type": "status", **result})
            elif msg.get("type") == "frame":
                result = camera_vitals_service.process_frame(msg)
                await websocket.send_json({"type": "update", **result})
            elif msg.get("type") == "stop":
                reading = camera_vitals_service.get_bpm_reading()
                await websocket.send_json({"type": "result", "bpm": reading.bpm, "hrv": reading.hrv_estimate})
                break
    except WebSocketDisconnect:
        pass


@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    from app.core.dependencies import authenticate_websocket
    from app.services.websocket_manager import ws_manager

    user = await authenticate_websocket(websocket, expected_user_id=user_id)
    if user is None:
        return
    await ws_manager.connect(websocket, user_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)
