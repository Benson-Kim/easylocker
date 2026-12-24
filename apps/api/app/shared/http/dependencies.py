from collections.abc import Callable, Iterator
from typing import Annotated, Any

from fastapi import Depends, Header, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.shared.errors import ValidationFailed
from app.shared.http.actor import CurrentActor
from app.shared.http.kernel import Kernel, get_kernel
from app.shared.idempotency import (
    StoredResponse,
    WriteRequest,
    hash_request,
    run_once,
    scope_of,
)
from app.shared.pagination import DEFAULT_LIMIT, MAX_CURSOR_LENGTH, MAX_LIMIT, PageRequest
from app.shared.request_context import RequestContext
from app.shared.uow import UnitOfWork, unit_of_work


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def request_context(
    request: Request, actor: CurrentActor, kernel: Annotated[Kernel, Depends(get_kernel)]
) -> RequestContext:
    return RequestContext(actor=actor, request_id=request.state.request_id, clock=kernel.clock)


CurrentContext = Annotated[RequestContext, Depends(request_context)]


def read_session(kernel: Annotated[Kernel, Depends(get_kernel)]) -> Iterator[Session]:
    with kernel.sessions() as session:
        yield session


ReadSession = Annotated[Session, Depends(read_session)]


def page_request(
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=MAX_CURSOR_LENGTH)] = None,
) -> PageRequest:
    return PageRequest(limit=limit, cursor=cursor)


Paging = Annotated[PageRequest, Depends(page_request)]


class WriteGate:
    """The only way a route writes: one transaction, once per idempotency key."""

    def __init__(self, kernel: Kernel, context: RequestContext, request: WriteRequest) -> None:
        self._kernel = kernel
        self._context = context
        self._request = request

    def run(self, work: Callable[[UnitOfWork], BaseModel], *, status_code: int = 200) -> Any:
        with unit_of_work(self._kernel.sessions, self._context) as uow:
            outcome = run_once(
                uow.session,
                self._request,
                self._context.now(),
                lambda: StoredResponse(status_code, jsonable_encoder(work(uow))),
            )
        headers = {"Idempotency-Replayed": "true"} if outcome.replayed else {}
        return JSONResponse(outcome.body, outcome.status_code, headers=headers)


async def write_gate(
    request: Request,
    context: CurrentContext,
    kernel: Annotated[Kernel, Depends(get_kernel)],
    idempotency_key: Annotated[
        str, Header(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    ],
) -> WriteGate:
    try:
        body = await request.json() if await request.body() else None
    except (ValueError, RecursionError):
        raise ValidationFailed("The request body is not valid JSON.") from None
    fingerprint = hash_request(request.method, request.url.path, request.url.query, body)
    return WriteGate(
        kernel, context, WriteRequest(idempotency_key, scope_of(context.actor), fingerprint)
    )


Writes = Annotated[WriteGate, Depends(write_gate)]
