from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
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
    CODE = "code"
    PAYMENT = "payment"
    MESSAGE = "message"
    BULK = "bulk"
    DEFAULT = "default"


class PermanentFailure(Exception):
    """Trying again cannot help."""


@dataclass(frozen=True)
class RetryLater:
    """What a handler returns when nothing is wrong but the answer is not there yet, such as a
    payment still pending. The message comes back after this long, until its retry window ends."""

    after: timedelta

    def __post_init__(self) -> None:
        if self.after <= timedelta(0):
            raise ValueError("wait for some time before trying again")


@dataclass(frozen=True)
class Message:
    """Delivered at least once. id is the same on every attempt: pass it to the provider, and key
    the handler's own records on it, so that a repeat has no second effect.

    attempt keeps counting when an operator requeues the message.
    """

    id: UUID
    topic: str
    payload: Mapping[str, Any]
    subject: Subject | None
    actor: Actor
    request_id: str
    attempt: int

    @property
    def redelivered(self) -> bool:
        """An earlier attempt may already have reached the provider."""
        return self.attempt > 1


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
    skips it. on_dead runs in the transaction that marks the message dead. max_threads limits how
    many of its lane's threads it may hold; by default one stays free for the lane's others.
    prepare runs when the worker starts, and raises when something handle needs is missing.
    """

    name: str
    topics: tuple[Topic, ...]
    handle: Callable[[Message, Work], RetryLater | None]
    lane: Lane = Lane.DEFAULT
    ordered: bool = False
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    timeout: timedelta = timedelta(seconds=10)
    max_threads: int | None = None
    on_dead: Callable[[Message, UnitOfWork], None] | None = None
    prepare: Callable[[], object] | None = None

    def __post_init__(self) -> None:
        if self.timeout * 2 > LEASE:
            raise ValueError(f"{self.name}: the timeout must be at most half the {LEASE} lease")
        if self.max_threads is not None and self.max_threads < 1:
            raise ValueError(f"{self.name}: a consumer needs at least one thread")


class Consumers:
    def __init__(self, consumers: Iterable[Consumer] = ()) -> None:
        self._by_name: dict[str, Consumer] = {}
        for consumer in consumers:
            if consumer.name in self._by_name:
                raise ValueError(f"two consumers are called {consumer.name}")
            self._by_name[consumer.name] = consumer

    def prepare(self, lanes: Collection[Lane]) -> None:
        for consumer in self._by_name.values():
            if consumer.prepare is not None and consumer.lane in lanes:
                consumer.prepare()

    def for_topic(self, topic: str) -> Sequence[Consumer]:
        return [consumer for consumer in self._by_name.values() if Topic(topic) in consumer.topics]

    def pairs(self, *, without: Collection[str] = ()) -> Sequence[tuple[str, str]]:
        """Every consumer name with each topic it takes."""
        return [
            (consumer.name, topic.name)
            for consumer in self._by_name.values()
            if consumer.name not in without
            for topic in consumer.topics
        ]

    def thread_limits(self, lane: Lane, threads: int) -> Mapping[str, int]:
        """How many of a lane's threads each of its consumers may hold at once."""
        sharing = [consumer for consumer in self._by_name.values() if consumer.lane is lane]
        usual = threads if len(sharing) == 1 else max(1, threads - 1)
        return {consumer.name: consumer.max_threads or usual for consumer in sharing}

    def ordered_names(self) -> Sequence[str]:
        return [consumer.name for consumer in self._by_name.values() if consumer.ordered]

    def named(self, name: str) -> Consumer:
        return self._by_name[name]
