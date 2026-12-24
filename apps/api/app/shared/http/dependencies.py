from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Query, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.shared.http.actor import CurrentPerson
from app.shared.http.kernel import Kernel, context_for, get_kernel
from app.shared.pagination import DEFAULT_LIMIT, MAX_CURSOR_LENGTH, MAX_LIMIT, PageRequest
from app.shared.request_context import RequestContext


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


CurrentKernel = Annotated[Kernel, Depends(get_kernel)]


def request_context(
    request: Request, actor: CurrentPerson, kernel: CurrentKernel
) -> RequestContext:
    return context_for(request, kernel, actor)


CurrentContext = Annotated[RequestContext, Depends(request_context)]


def read_session(kernel: CurrentKernel) -> Iterator[Session]:
    with kernel.transactions.sessions() as session:
        yield session


ReadSession = Annotated[Session, Depends(read_session)]


def page_request(
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=MAX_CURSOR_LENGTH)] = None,
) -> PageRequest:
    return PageRequest(limit=limit, cursor=cursor)


Paging = Annotated[PageRequest, Depends(page_request)]
