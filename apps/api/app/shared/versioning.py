from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import Base
from app.shared.errors import StaleVersion


class Versioned:
    id: Mapped[UUID]
    version: Mapped[int] = mapped_column(default=1)


def update_versioned(
    session: Session,
    table: type[Base],
    row_id: UUID,
    *,
    expected_version: int,
    values: Mapping[str, Any],
) -> None:
    columns = table.__table__.c
    changed = session.execute(
        update(table)
        .where(columns.id == row_id, columns.version == expected_version)
        .values(**values, version=expected_version + 1)
        .returning(columns.id)
        .execution_options(synchronize_session=False)
    )
    if changed.first() is None:
        raise StaleVersion
