"""Structured error handling middleware for AdapFit.

Provides consistent error responses across all endpoints.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Global error handler that returns structured JSON errors."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        # Reuse the id the request-id middleware put on the request when it is there,
        # so the header, the body and the log line carry one value.
        request_id = getattr(request.state, "request_id", "") or str(uuid.uuid4())[:8]
        request.state.request_id = request_id
        start = time.perf_counter()

        try:
            response = await call_next(request)
            elapsed = (time.perf_counter() - start) * 1000

            # Add request ID and timing headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{elapsed:.1f}ms"

            return response

        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": {
                        "type": "http_error",
                        "status_code": exc.status_code,
                        "detail": str(exc.detail),
                        "request_id": request_id,
                    }
                },
                headers={"X-Request-ID": request_id},
            )

        except ValueError as exc:
            return JSONResponse(
                status_code=422,
                content={
                    "error": {
                        "type": "validation_error",
                        "status_code": 422,
                        "detail": str(exc),
                        "request_id": request_id,
                    }
                },
                headers={"X-Request-ID": request_id},
            )

        except Exception:
            # Log the full traceback with the same id, but don't expose internals.
            logging.getLogger("adapfit.errors").exception(
                "unhandled error on %s %s (request_id=%s)", request.method, request.url.path, request_id
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "type": "internal_error",
                        "status_code": 500,
                        "detail": "An internal error occurred. Please try again.",
                        "request_id": request_id,
                    }
                },
                headers={"X-Request-ID": request_id},
            )
