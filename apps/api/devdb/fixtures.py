import secrets
from collections.abc import Iterator
from dataclasses import dataclass

import pytest

from app.models import metadata
from app.shared.database import REFERENCE
from devdb import sample_schema, schema
from devdb.cluster import APP, OWNER, Cluster
from devdb.throwaway import throwaway_cluster

TEMPLATE = "migrated_template"
SAMPLE_TEMPLATE = "sample_template"


@dataclass(frozen=True)
class Database:
    cluster: Cluster
    name: str

    @property
    def app_url(self) -> str:
        return self.cluster.url(APP, self.name)

    @property
    def owner_url(self) -> str:
        return self.cluster.url(OWNER, self.name)


@pytest.fixture(scope="session")
def postgres_cluster() -> Iterator[Cluster]:
    with throwaway_cluster() as cluster:
        yield cluster


@pytest.fixture
def empty_database(postgres_cluster: Cluster) -> Iterator[Database]:
    name = f"test_{secrets.token_hex(6)}"
    postgres_cluster.create_database(name)
    yield Database(postgres_cluster, name)
    postgres_cluster.drop_database(name)


@pytest.fixture(scope="session")
def migrated_template(postgres_cluster: Cluster) -> str:
    postgres_cluster.create_database(TEMPLATE)
    schema.upgrade(postgres_cluster.url(OWNER, TEMPLATE))
    return TEMPLATE


@pytest.fixture
def fresh_database(postgres_cluster: Cluster, migrated_template: str) -> Iterator[Database]:
    """A migrated database of its own, for tests that change the schema or break the server."""
    name = f"test_{secrets.token_hex(6)}"
    postgres_cluster.create_database(name, template=migrated_template)
    yield Database(postgres_cluster, name)
    postgres_cluster.drop_database(name)


@pytest.fixture(scope="session")
def sample_template(postgres_cluster: Cluster, migrated_template: str) -> str:
    """The migrated schema plus the sample feature's tables."""
    postgres_cluster.create_database(SAMPLE_TEMPLATE, template=migrated_template)
    sample_schema.create(postgres_cluster.url(OWNER, SAMPLE_TEMPLATE))
    return SAMPLE_TEMPLATE


@pytest.fixture
def fresh_sample_database(postgres_cluster: Cluster, sample_template: str) -> Iterator[Database]:
    """As fresh_database, with the sample feature's tables."""
    name = f"test_{secrets.token_hex(6)}"
    postgres_cluster.create_database(name, template=sample_template)
    yield Database(postgres_cluster, name)
    postgres_cluster.drop_database(name)


@pytest.fixture(scope="session")
def shared_database(postgres_cluster: Cluster, sample_template: str) -> Database:
    postgres_cluster.create_database("shared", template=sample_template)
    return Database(postgres_cluster, "shared")


@pytest.fixture
def database(shared_database: Database) -> Iterator[Database]:
    """The shared database with the sample tables, emptied after each test. Rows that migrations
    write, such as the roles, stay."""
    yield shared_database
    kept = [table.name for table in metadata.tables.values() if table.info.get(REFERENCE)]
    shared_database.cluster.empty_tables(shared_database.name, keep=kept)
