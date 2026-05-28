"""Request logging middleware with correlation ID injection."""
from __future__ import annotations

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

log = structlog.get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Injects a correlation ID into each request and logs request/response."""

    SKIP_PATHS = {"/metrics", "/api/v1/health", "/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[override]
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        request.state.correlation_id = correlation_id

        start = time.perf_counter()

        if request.url.path not in self.SKIP_PATHS:
            log.info(
                "request_started",
                method=request.method,
                path=request.url.path,
                correlation_id=correlation_id,
                client=request.client.host if request.client else "unknown",
            )

        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000

        response.headers["X-Correlation-ID"] = correlation_id

        if request.url.path not in self.SKIP_PATHS:
            log.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
                correlation_id=correlation_id,
            )

        return response
