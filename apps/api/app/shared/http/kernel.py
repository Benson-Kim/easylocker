from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

from fastapi import Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.shared.clock import Clock
from app.shared.request_context import Actor, RequestContext
from app.shared.request_hash import RequestHasher
from app.shared.secret import Secret
from app.shared.settings import Settings
from app.shared.standing import (
    IsOwn,
    NamesOf,
    StillHold,
    everybodys_own,
    nobody_known,
    nobody_named,
)
from app.shared.uow import Transactions

Result = TypeVar("Result")

Authenticate = Callable[[Secret | None], Actor]
"""Turns the token a request carries into the person it belongs to, or raises Unauthenticated."""


@dataclass(frozen=True)
class Kernel:
    """What the running application shares between requests. Built once, at startup."""

    settings: Settings
    engine: Engine
    transactions: Transactions
    clock: Clock
    hasher: RequestHasher
    authenticate: Authenticate
    still_hold: StillHold = nobody_known
    names_of: NamesOf = nobody_named
    is_own: IsOwn = everybodys_own

    def read(self, load: Callable[[Session], Result]) -> Result:
        """One short read whose connection is free again when it returns. Authentication uses it
        before the endpoint runs, so load must return plain values and not open a second read."""
        with self.transactions.sessions() as session:
            return load(session)


def get_kernel(request: Request) -> Kernel:
    kernel: Kernel = request.app.state.kernel
    return kernel


def context_for(request: Request, kernel: Kernel, actor: Actor) -> RequestContext:
    return RequestContext(actor=actor, request_id=request.state.request_id, clock=kernel.clock)
