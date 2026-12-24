import logging
from collections.abc import Iterator

import pytest
from devdb.callers import Caller, settings_for
from devdb.clock import FrozenClock
from devdb.fixtures import (
    Database,
    database,
    empty_database,
    fresh_database,
    migrated_template,
    postgres_cluster,
    shared_database,
)
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app

__all__ = [
    "database",
    "empty_database",
    "fresh_database",
    "migrated_template",
    "postgres_cluster",
    "shared_database",
]


@pytest.fixture(autouse=True)
def _restore_logging() -> Iterator[None]:
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    yield
    root.handlers, root.level = handlers, level


@pytest.fixture
def clock() -> FrozenClock:
    return FrozenClock()


@pytest.fixture
def api(database: Database, clock: FrozenClock) -> FastAPI:
    return create_app(settings_for(database), clock)


@pytest.fixture
def client(api: FastAPI) -> Iterator[TestClient]:
    with TestClient(api) as running:
        yield running


@pytest.fixture
def caller(client: TestClient) -> Caller:
    return Caller(client)


@pytest.fixture
def outsider(client: TestClient) -> Caller:
    return Caller(client)


@pytest.fixture
def rows(database: Database):
    def count(table: str) -> int:
        with database.cluster.connect_admin(database.name) as connection:
            return connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]  # noqa: S608

    return count
