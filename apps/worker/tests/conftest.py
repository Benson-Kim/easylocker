from collections.abc import Iterator
from uuid import uuid4

import pytest
from devdb.clock import FrozenClock
from devdb.deliveries import TOPIC, every
from devdb.fixtures import (
    Database,
    database,
    migrated_template,
    postgres_cluster,
    sample_template,
    shared_database,
)
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.shared.consumers import Consumer, Consumers
from app.shared.engine import build_engine, build_sessions
from app.shared.outbox import OutboxRow
from app.shared.ports import Subject, Topic
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import Transactions

__all__ = [
    "database",
    "migrated_template",
    "postgres_cluster",
    "sample_template",
    "shared_database",
]


@pytest.fixture
def clock() -> FrozenClock:
    return FrozenClock()


@pytest.fixture
def engine(database: Database) -> Iterator[Engine]:
    built = build_engine(database.app_url)
    yield built
    built.dispose()


@pytest.fixture
def sessions(engine: Engine) -> sessionmaker[Session]:
    return build_sessions(engine)


@pytest.fixture
def context(clock: FrozenClock) -> RequestContext:
    return RequestContext(Actor.person(uuid4(), uuid4()), "request-1", clock)


@pytest.fixture
def enqueue(sessions, context):
    """Writes events for the given consumers and commits them."""

    def put(
        *consumers: Consumer,
        topic: Topic = TOPIC,
        subject: Subject | None = None,
        available_at=None,
        **payload,
    ) -> None:
        with Transactions(sessions, Consumers(consumers)).begin(context) as uow:
            uow.outbox.enqueue(topic, payload, subject=subject, available_at=available_at)

    return put


@pytest.fixture
def stored(sessions):
    def read() -> OutboxRow:
        (row,) = every(sessions)
        return row

    return read
