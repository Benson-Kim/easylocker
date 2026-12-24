from collections.abc import Callable
from dataclasses import dataclass
from uuid import uuid4

from app.shared.clock import Clock
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import Transactions


@dataclass(frozen=True)
class Job:
    """Work the worker repeats every minute. run returns how many records it changed, and must be
    harmless when two workers run it at the same time."""

    name: str
    run: Callable[[Transactions, Clock], int]


def job_context(clock: Clock) -> RequestContext:
    return RequestContext(Actor.system(), uuid4().hex, clock)
