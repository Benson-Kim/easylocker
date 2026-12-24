from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.shared.http.dependencies import CurrentContext, CurrentKernel
from app.shared.http.kernel import Kernel, context_for
from app.shared.http.views import ReadView, render
from app.shared.request_context import Actor, RequestContext

READ_ENTRY = "is_read_entry"


class Reads:
    """Answers a read with the time its data was read. The connection goes back to the pool before
    the response is sent."""

    def __init__(self, kernel: Kernel, context: RequestContext) -> None:
        self._kernel = kernel
        self.context = context

    def run(self, load: Callable[[Session], Any], *, view: type[ReadView]) -> JSONResponse:
        as_of = self.context.now()
        body = self._kernel.read(lambda session: render(load(session), view, as_of))
        return JSONResponse(body)


def signed_in_reads(kernel: CurrentKernel, context: CurrentContext) -> Reads:
    return Reads(kernel, context)


def public_reads(request: Request, kernel: CurrentKernel) -> Reads:
    return Reads(kernel, context_for(request, kernel, Actor.anonymous()))


signed_in_reads.__dict__[READ_ENTRY] = True
public_reads.__dict__[READ_ENTRY] = True


def is_read_entry(dependency: object) -> bool:
    return getattr(dependency, READ_ENTRY, False) is True


SignedInReads = Annotated[Reads, Depends(signed_in_reads)]
AnonymousReads = Annotated[Reads, Depends(public_reads)]
