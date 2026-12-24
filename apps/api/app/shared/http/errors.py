import logging
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import DataError, IntegrityError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException

from app.shared.errors import (
    AppError,
    Conflict,
    Forbidden,
    NotFound,
    TooLarge,
    Unauthenticated,
    Unavailable,
    ValidationFailed,
)
from app.shared.failures import database_facts
from app.shared.logs import log_event, request_id_in_scope

logger = logging.getLogger(__name__)

RETRY_AFTER = {"Retry-After": "2"}

STATUS_BY_ERROR: Mapping[type[AppError], int] = {
    ValidationFailed: 422,
    Unauthenticated: 401,
    Forbidden: 403,
    NotFound: 404,
    Conflict: 409,
    TooLarge: 413,
    Unavailable: 503,
}
CODE_BY_STATUS = {404: "not_found", 405: "method_not_allowed", 413: TooLarge.code}
UNIQUE_VIOLATION = "23505"
EXCLUSION_VIOLATION = "23P01"


class FieldProblem(BaseModel):
    location: list[str | int]
    kind: str
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    reference: str
    fields: list[FieldProblem] = []


class ErrorBody(BaseModel):
    error: ErrorDetail


def status_of(error: AppError) -> int:
    for kind in type(error).__mro__:
        if kind in STATUS_BY_ERROR:
            return STATUS_BY_ERROR[kind]
    return 400


def error_response(
    status: int,
    code: str,
    message: str,
    *,
    fields: Sequence[FieldProblem] = (),
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    detail = ErrorDetail(
        code=code,
        message=message,
        reference=request_id_in_scope.get() or "unknown",
        fields=list(fields),
    )
    return JSONResponse(ErrorBody(error=detail).model_dump(), status, headers=dict(headers or {}))


def app_error_response(error: AppError) -> JSONResponse:
    status = status_of(error)
    headers = RETRY_AFTER if status == 503 else None
    return error_response(status, error.code, error.message, headers=headers)


def _field_problems(errors: Sequence[Any]) -> list[FieldProblem]:
    return [
        FieldProblem(location=list(item["loc"]), kind=item["type"], message=item["msg"])
        for item in errors
    ]


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def refused(_: Request, error: AppError) -> JSONResponse:
        log_event(logger, logging.INFO, "request.refused", reason=error.code)
        return app_error_response(error)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, error: RequestValidationError) -> JSONResponse:
        refusal = ValidationFailed()
        problems = _field_problems(error.errors())
        return error_response(422, refusal.code, refusal.message, fields=problems)

    @app.exception_handler(DataError)
    async def unstorable(_: Request, error: DataError) -> JSONResponse:
        log_event(logger, logging.WARNING, "database.value_refused", **database_facts(error))
        return app_error_response(ValidationFailed())

    @app.exception_handler(IntegrityError)
    async def clash(_: Request, error: IntegrityError) -> JSONResponse:
        facts = database_facts(error)
        if facts.get("sqlstate") not in {UNIQUE_VIOLATION, EXCLUSION_VIOLATION}:
            raise error
        log_event(logger, logging.WARNING, "database.constraint_refused", **facts)
        return app_error_response(Conflict())

    @app.exception_handler(OperationalError)
    @app.exception_handler(PoolTimeout)
    async def unavailable(_: Request, error: Exception) -> JSONResponse:
        log_event(logger, logging.ERROR, "database.unavailable", failure=error)
        return app_error_response(Unavailable())

    @app.exception_handler(HTTPException)
    async def protocol(_: Request, error: HTTPException) -> JSONResponse:
        code = CODE_BY_STATUS.get(error.status_code, "request_refused")
        return error_response(error.status_code, code, str(error.detail), headers=error.headers)
