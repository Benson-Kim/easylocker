from dataclasses import dataclass

from fastapi import Request
from sqlalchemy import Engine

from app.shared.clock import Clock
from app.shared.request_context import Actor, RequestContext
from app.shared.settings import Settings
from app.shared.uow import Transactions


@dataclass(frozen=True)
class Kernel:
    """What the running application shares between requests. Built once, at startup."""

    settings: Settings
    engine: Engine
    transactions: Transactions
    clock: Clock


def get_kernel(request: Request) -> Kernel:
    kernel: Kernel = request.app.state.kernel
    return kernel


def context_for(request: Request, kernel: Kernel, actor: Actor) -> RequestContext:
    return RequestContext(actor=actor, request_id=request.state.request_id, clock=kernel.clock)
