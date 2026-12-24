from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.errors import StaleVersion
from app.shared.scope import Scope
from app.shared.tenancy import OrganisationOwned, within


class Versioned:
    id: Mapped[UUID]
    version: Mapped[int] = mapped_column(default=1)


class VersionedRecord(Versioned, OrganisationOwned):
    pass


def update_versioned(
    session: Session,
    table: type[VersionedRecord],
    row_id: UUID,
    *,
    scope: Scope,
    expected_version: int,
    values: Mapping[str, Any],
) -> None:
    changed = session.execute(
        within(
            update(table)
            .where(table.id == row_id, table.version == expected_version)
            .values(**values, version=expected_version + 1),
            table,
            scope,
        )
        .returning(table.id)
        .execution_options(synchronize_session=False)
    )
    if changed.first() is None:
        raise StaleVersion
