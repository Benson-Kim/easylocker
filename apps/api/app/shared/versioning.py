from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.errors import StaleVersion
from app.shared.tenancy import Reach, within


class Versioned:
    id: Mapped[UUID]
    version: Mapped[int] = mapped_column(default=1)


def update_versioned(
    session: Session,
    table: type[Versioned],
    row_id: UUID,
    *,
    expected_version: int,
    new_version: int,
    values: Mapping[str, Any],
    reach: Reach | None = None,
) -> None:
    """Saves a record that was read at expected_version, or raises StaleVersion.

    new_version comes from the aggregate, which may have moved several versions in one
    transaction. reach is required for guarded tables.
    """
    if new_version <= expected_version:
        raise ValueError("a saved record must have moved to a later version")
    statement = update(table).where(table.id == row_id, table.version == expected_version)
    if reach is not None:
        statement = within(statement, table, reach)
    changed = session.execute(
        statement.values(**values, version=new_version)
        .returning(table.id)
        .execution_options(synchronize_session=False)
    )
    if changed.first() is None:
        raise StaleVersion
