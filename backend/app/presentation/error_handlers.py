"""Error handlers — map domain exceptions to the standard error envelope."""

from __future__ import annotations

import logging
import traceback
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.application.dtos.common import ErrorBody, ErrorEnvelope
from app.settings import get_settings

logger = logging.getLogger(__name__)


def _envelope(*, code: str, message: str, status: int, details: dict | None = None, trace_id: str | None = None):
    body = ErrorEnvelope(error=ErrorBody(code=code, message=message, details=details or {}, trace_id=trace_id))
    return JSONResponse(status_code=status, content=body.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exc(_: Request, exc: StarletteHTTPException):
        return _envelope(
            code=f"http.{exc.status_code}",
            message=str(exc.detail) if exc.detail else "request failed",
            status=exc.status_code,
        )

    @app.exception_handler(HTTPException)
    async def http_exc2(_: Request, exc: HTTPException):
        return _envelope(
            code=f"http.{exc.status_code}",
            message=str(exc.detail) if exc.detail else "request failed",
            status=exc.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exc(_: Request, exc: RequestValidationError):
        return _envelope(
            code="validation.failed",
            message="invalid request",
            status=422,
            details={"errors": exc.errors()},
        )

    @app.exception_handler(LookupError)
    async def not_found(_: Request, exc: LookupError):
        return _envelope(code="not_found", message=str(exc), status=404)

    @app.exception_handler(ValueError)
    async def bad_request(_: Request, exc: ValueError):
        return _envelope(code="bad_request", message=str(exc), status=400)

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception):
        trace_id = str(uuid4())
        logger.error("unhandled error trace_id=%s exc=%s\n%s", trace_id, exc, traceback.format_exc())
        return _envelope(
            code="internal_error",
            message="internal error",
            status=500,
            details={"trace_id": trace_id},
            trace_id=trace_id,
        )
