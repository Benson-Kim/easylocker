from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID

from app.shared.clock import Clock
from app.shared.ports import Subject, Topic
from app.shared.request_context import Actor, RequestContext
from app.shared.retry import RetryPolicy
from app.shared.uow import Transactions, UnitOfWork

LEASE = timedelta(seconds=60)


class Lane(str, Enum):
    """Lanes do not wait for each other. A slow provider delays only its own."""

    UNLOCK = "unlock"
    PAYMENT = "payment"
    MESSAGE = "message"
    BULK = "bulk"
    DEFAULT = "default"


class PermanentFailure(Exception):
    """Trying again cannot help."""


@dataclass(frozen=True)
class Message:
    """Delivered at least once. id is the same on every attempt: pass it to the provider, and key
    the handler's own records on it, so that a repeat has no second effect."""

    id: UUID
    topic: str
    payload: Mapping[str, Any]
    subject: Subject | None
    actor: Actor
    request_id: str
    attempt: int


@dataclass(frozen=True)
class Work:
    """What a handler may use. Never hold a transaction open across a provider call."""

    transactions: Transactions
    context: RequestContext
    deadline: datetime

    @property
    def clock(self) -> Clock:
        return self.context.clock

    def unit_of_work(self) -> AbstractContextManager[UnitOfWork]:
        return self.transactions.begin(self.context)

    def time_left(self) -> timedelta:
        return max(timedelta(0), self.deadline - self.clock.now())


@dataclass(frozen=True)
class Consumer:
    """One reaction to one or more topics, with its own rows, retries and lane.

    ordered delivers a subject's events, across all of these topics, one at a time in the order
    they were written. A dead message then holds back its own subject until someone requeues or
    skips it. on_dead runs in the transaction that marks the message dead.
    """

    name: str
    topics: tuple[Topic, ...]
    handle: Callable[[Message, Work], None]
    lane: Lane = Lane.DEFAULT
    ordered: bool = False
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    timeout: timedelta = timedelta(seconds=10)
    on_dead: Callable[[Message, UnitOfWork], None] | None = None

    def __post_init__(self) -> None:
        if self.timeout * 2 > LEASE:
            raise ValueError(f"{self.name}: the timeout must be at most half the {LEASE} lease")


class Consumers:
    def __init__(self, consumers: Iterable[Consumer] = ()) -> None:
        self._by_name: dict[str, Consumer] = {}
        for consumer in consumers:
            if consumer.name in self._by_name:
                raise ValueError(f"two consumers are called {consumer.name}")
            self._by_name[consumer.name] = consumer

    def for_topic(self, topic: str) -> Sequence[Consumer]:
        return [consumer for consumer in self._by_name.values() if Topic(topic) in consumer.topics]

    def names(self) -> Sequence[str]:
        return list(self._by_name)

    def ordered_names(self) -> Sequence[str]:
        return [consumer.name for consumer in self._by_name.values() if consumer.ordered]

    def named(self, name: str) -> Consumer:
        return self._by_name[name]
