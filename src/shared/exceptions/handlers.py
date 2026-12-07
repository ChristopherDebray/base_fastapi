"""HTTP responses for errors. Technical messages never reach the client."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from src.shared.exceptions.domain_exceptions import (
    AuthenticationError,
    DomainException,
    DuplicateEntityError,
    EntityNotFoundError,
    ExternalServiceError,
    InvalidOperationError,
    PermissionDeniedError,
    ProviderNotConfiguredError,
    ValidationError,
)

logger = logging.getLogger(__name__)

_STATUS_CODES: dict[type[Exception], int] = {
    AuthenticationError: 401,
    PermissionDeniedError: 403,
    ProviderNotConfiguredError: 503,
    EntityNotFoundError: 404,
    DuplicateEntityError: 409,
    InvalidOperationError: 409,
    ValidationError: 422,
    ExternalServiceError: 502,
}


async def _handle_domain_error(request: Request, error: Exception) -> JSONResponse:
    status_code = _STATUS_CODES.get(type(error), 400)
    return JSONResponse({"detail": str(error)}, status_code=status_code)


async def _handle_integrity_error(request: Request, error: Exception) -> JSONResponse:
    logger.warning("Integrity error on %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Conflict with existing data"}, status_code=409)


async def _handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    logger.error(
        "Unhandled error on %s %s", request.method, request.url.path, exc_info=error
    )
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainException, _handle_domain_error)
    app.add_exception_handler(IntegrityError, _handle_integrity_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
