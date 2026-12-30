from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query, Request
from pydantic import BaseModel, ConfigDict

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


def page_request(
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=MAX_CURSOR_LENGTH)] = None,
) -> PageRequest:
    return PageRequest(limit=limit, cursor=cursor)


async def raw_body(request: Request) -> bytes:
    """The body exactly as it was sent, for a signature over it."""
    return await request.body()


RawBody = Annotated[bytes, Depends(raw_body)]
Paging = Annotated[PageRequest, Depends(page_request)]

ExpectedOrganisation = Annotated[
    UUID | None,
    Header(
        description="The organisation your page shows. When the person works for another one by"
        " now, the request is refused with `organisation_changed`. A write leaves no trace then, so"
        " the same idempotency key works after switching back. Send it with every request. It is"
        " not looked at where people see or change their own account, or choose an organisation."
    ),
]
