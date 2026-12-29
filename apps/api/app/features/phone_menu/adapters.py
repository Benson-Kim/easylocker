from dataclasses import fields
from datetime import datetime

from sqlalchemy import and_, delete, inspect, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.phone_menu.domain.session import MenuSession
from app.features.phone_menu.tables import MenuSessionRow
from app.shared.tenancy import SCOPED, within

_COLUMNS = [item.name for item in fields(MenuSession)]
_FIXED = frozenset({"id", "provider", "reference", "phone", "created_at"})


class SqlMenuSessions:
    def __init__(self, session: Session) -> None:
        self._session = session

    def open(self, session: MenuSession) -> MenuSession:
        row = MenuSessionRow
        self._session.execute(
            insert(row)
            .values({name: getattr(session, name) for name in _COLUMNS})
            .on_conflict_do_nothing(index_elements=["provider", "reference"])
            .execution_options(**{SCOPED: frozenset({inspect(row).selectable})})
        )
        mine = and_(row.provider == session.provider, row.reference == session.reference)
        found = self._session.scalars(within(select(row), row, mine).with_for_update()).one()
        return MenuSession(**{name: getattr(found, name) for name in _COLUMNS})

    def save(self, session: MenuSession) -> None:
        row = MenuSessionRow
        changed = {name: getattr(session, name) for name in _COLUMNS if name not in _FIXED}
        self._session.execute(
            within(update(row), row, row.id == session.id)
            .values(**changed)
            .execution_options(synchronize_session=False)
        )

    def forget(self, before: datetime, at_most: int) -> int:
        row = MenuSessionRow
        old = within(select(row.id), row, row.created_at < before).limit(at_most)
        gone = self._session.scalars(
            within(delete(row), row, true())
            .where(row.id.in_(old))
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        return len(gone.all())
