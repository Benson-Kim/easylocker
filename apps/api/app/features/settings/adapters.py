from uuid import UUID

from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.request import RequestStatus, SettingRequest, already_asked
from app.features.settings.domain.scopes import ScopeKind, SettingScope
from app.features.settings.tables import SettingRequestRow, SettingRow, stored_kind
from app.shared.access import Permission
from app.shared.errors import StaleVersion
from app.shared.standing import StillHold
from app.shared.versioning import update_versioned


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
                approved_by=change.approved_by,
            )
            .on_conflict_do_nothing()
            .returning(SettingRow.id)
        )
        if added.first() is None:
            raise StaleVersion


class SqlSettingRequests:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, request: SettingRequest) -> None:
        added = self._session.execute(
            insert(SettingRequestRow)
            .values(
                id=request.id,
                name=request.name,
                scope_kind=stored_kind(request.scope),
                scope_id=request.scope.id,
                value=request.value,
                setting_revision=request.setting_revision,
                effective_from=request.effective_from,
                reason=request.reason,
                requested_by=request.requested_by,
                status=request.status.value,
                expires_at=request.expires_at,
                version=request.version,
                created_at=request.created_at,
                updated_at=request.updated_at,
            )
            .on_conflict_do_nothing()
            .returning(SettingRequestRow.id)
        )
        if added.first() is None:
            raise already_asked()

    def find_locked(self, request_id: UUID) -> SettingRequest | None:
        return self._one(SettingRequestRow.id == request_id)

    def open_for(self, name: str, scope: SettingScope) -> SettingRequest | None:
        return self._one(
            and_(
                SettingRequestRow.name == name,
                SettingRequestRow.scope_kind.is_not_distinct_from(stored_kind(scope)),
                SettingRequestRow.scope_id.is_not_distinct_from(scope.id),
                SettingRequestRow.status == RequestStatus.OPEN.value,
            )
        )

    def _one(self, wanted: ColumnElement[bool]) -> SettingRequest | None:
        statement = select(SettingRequestRow).where(wanted).with_for_update()
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return _to_request(row) if row else None

    def save(self, request: SettingRequest, expected_version: int) -> None:
        update_versioned(
            self._session,
            SettingRequestRow,
            request.id,
            expected_version=expected_version,
            new_version=request.version,
            values={
                "status": request.status.value,
                "decided_by": request.decided_by,
                "decided_at": request.decided_at,
                "updated_at": request.updated_at,
            },
        )


def _to_request(row: SettingRequestRow) -> SettingRequest:
    return SettingRequest(
        id=row.id,
        name=row.name,
        scope=SettingScope(ScopeKind(row.scope_kind or ScopeKind.PLATFORM.value), row.scope_id),
        value=row.value,
        setting_revision=row.setting_revision,
        effective_from=row.effective_from,
        reason=row.reason,
        requested_by=row.requested_by,
        status=RequestStatus(row.status),
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class StandingNow:
    def __init__(self, session: Session, still_hold: StillHold) -> None:
        self._session = session
        self._still_hold = still_hold

    def may_still_ask(self, person_id: UUID) -> bool:
        return self._still_hold(self._session, [person_id], Permission.SETTINGS_MANAGE)
