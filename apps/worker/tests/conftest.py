from collections.abc import Iterator

import pytest
from devdb.clock import FrozenClock
from devdb.fixtures import Database, database, migrated_template, postgres_cluster, shared_database
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.shared.engine import build_engine

__all__ = ["database", "migrated_template", "postgres_cluster", "shared_database"]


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
    return sessionmaker(engine)
