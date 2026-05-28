"""Global exception handlers for consistent error responses."""
from __future__ import annotations

import structlog
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse
from sqlalchemy.exc import IntegrityError

log = structlog.get_logger(__name__)


class ETLCopilotError(Exception):
    """Base application exception."""
    def __init__(self, message: str, status_code: int = 500) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class PipelineNotFoundError(ETLCopilotError):
    def __init__(self, pipeline_id: str) -> None:
        super().__init__(f"Pipeline '{pipeline_id}' not found", 404)


class DatasetNotFoundError(ETLCopilotError):
    def __init__(self, dataset_id: str) -> None:
        super().__init__(f"Dataset '{dataset_id}' not found", 404)


class SchemaNotFoundError(ETLCopilotError):
    def __init__(self, schema_id: str) -> None:
        super().__init__(f"Schema '{schema_id}' not found", 404)


class LLMGenerationError(ETLCopilotError):
    def __init__(self, message: str) -> None:
        super().__init__(f"LLM generation failed: {message}", 502)


class ValidationError(ETLCopilotError):
    def __init__(self, message: str) -> None:
        super().__init__(f"Validation failed: {message}", 422)


class RateLimitExceededError(ETLCopilotError):
    def __init__(self) -> None:
        super().__init__("Rate limit exceeded. Please retry later.", 429)


class InsufficientPermissionsError(ETLCopilotError):
    def __init__(self) -> None:
        super().__init__("Insufficient permissions for this operation.", 403)


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the FastAPI app."""

    @app.exception_handler(ETLCopilotError)
    async def etl_error_handler(request: Request, exc: ETLCopilotError) -> ORJSONResponse:
        log.warning("application_error", error=exc.message, path=request.url.path)
        return ORJSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "type": type(exc).__name__},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> ORJSONResponse:
        errors = [
            {"field": ".".join(str(l) for l in e["loc"]), "message": e["msg"]}
            for e in exc.errors()
        ]
        log.warning("validation_error", errors=errors, path=request.url.path)
        return ORJSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Request validation failed", "errors": errors},
        )

    @app.exception_handler(IntegrityError)
    async def db_integrity_handler(request: Request, exc: IntegrityError) -> ORJSONResponse:
        log.error("database_integrity_error", error=str(exc), path=request.url.path)
        return ORJSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "A resource with the same unique key already exists."},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> ORJSONResponse:
        return ORJSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> ORJSONResponse:
        log.exception("unhandled_exception", error=str(exc), path=request.url.path)
        return ORJSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal server error occurred."},
        )
