from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.scopes import SettingScope
from app.features.settings.tables import SettingRow, stored_kind
from app.shared.errors import StaleVersion


class SqlSettingChanges:
    def __init__(self, session: Session) -> None:
        self._session = session

    def latest_revision(self, name: str, scope: SettingScope) -> int:
        found = self._session.scalar(
            select(func.max(SettingRow.revision)).where(
                SettingRow.name == name,
                SettingRow.scope_kind.is_not_distinct_from(stored_kind(scope)),
                SettingRow.scope_id.is_not_distinct_from(scope.id),
            )
        )
        return found or 0

    def add(self, change: SettingChange) -> None:
        added = self._session.execute(
            insert(SettingRow)
            .values(
                id=change.id,
                name=change.name,
                scope_kind=stored_kind(change.scope),
                scope_id=change.scope.id,
                value=change.value,
                effective_from=change.effective_from,
                revision=change.revision,
                changed_by=change.changed_by,
                created_at=change.created_at,
                reason=change.reason,
            )
            .on_conflict_do_nothing()
            .returning(SettingRow.id)
        )
        if added.first() is None:
            raise StaleVersion
