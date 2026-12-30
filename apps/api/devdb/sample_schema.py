from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine

from app.shared.table_access import allow_insert_update
from devdb.sample.tables import SampleBase


def create(owner_url: str) -> None:
    engine = create_engine(owner_url)
    with engine.begin() as connection:
        SampleBase.metadata.create_all(connection)
        with Operations.context(MigrationContext.configure(connection)):
            for table in SampleBase.metadata.tables:
                allow_insert_update(table)
    engine.dispose()
