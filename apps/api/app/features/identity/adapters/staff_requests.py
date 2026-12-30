from collections.abc import Callable
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.roles import Role
from app.features.identity.domain.staff_request import (
    NewColleague,
    PresentRole,
    StaffRequest,
    StaffRequestStatus,
    already_asked,
)
from app.features.identity.tables import StaffRequestRow
from app.features.settings.queries import (
    APPROVALS_VALID_HOURS,
    INVITATIONS_VALID_DAYS,
    STAFF_FRESH_MINUTES,
    SqlSettingValues,
)
from app.shared.access import Permission
from app.shared.scope import Scope
from app.shared.tenancy import Reach, within
from app.shared.versioning import update_versioned

GIVEN = (
    StaffRequestStatus.APPROVED.value,
    StaffRequestStatus.ALONE.value,
    StaffRequestStatus.EMERGENCY.value,
)


class SqlStaffRequests:
    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, request: StaffRequest) -> None:
        new = request.about if isinstance(request.about, NewColleague) else None
        present = request.about if isinstance(request.about, PresentRole) else None
        row = StaffRequestRow(
            id=request.id,
            organisation_id=request.organisation_id,
            full_name=new.full_name if new else None,
            phone=new.phone if new else None,
            member_id=request.member_id,
            member_version=present.version if present else None,
            role=request.role.value,
            reason=request.reason,
            requested_by=request.requested_by,
            status=request.status.value,
            expires_at=request.expires_at,
            version=request.version,
            created_at=request.created_at,
            updated_at=request.updated_at,
        )
        try:
            with self._database.begin_nested():
                self._database.add(row)
        except IntegrityError:
            raise already_asked() from None

    def find_locked(self, scope: Scope, request_id: UUID) -> StaffRequest | None:
        return self._one(scope, StaffRequestRow.id == request_id)

    def open_about(
        self, organisation_id: UUID, about: NewColleague | PresentRole
    ) -> StaffRequest | None:
        same = (
            StaffRequestRow.phone == about.phone
            if isinstance(about, NewColleague)
            else and_(StaffRequestRow.member_id == about.member_id, StaffRequestRow.phone.is_(None))
        )
        still_open = StaffRequestRow.status == StaffRequestStatus.OPEN.value
        return self._one(Scope.organisation(organisation_id), and_(same, still_open))

    def last_given(self, member_id: UUID, role: Role) -> StaffRequest | None:
        mine = and_(
            StaffRequestRow.member_id == member_id,
            StaffRequestRow.role == role.value,
            StaffRequestRow.status.in_(GIVEN),
        )
        newest = within(select(StaffRequestRow), StaffRequestRow, mine).order_by(
            StaffRequestRow.updated_at.desc(), StaffRequestRow.id
        )
        row = self._database.scalars(newest.limit(1)).one_or_none()
        return _to_request(row) if row else None

    def _one(self, reach: Reach, wanted: ColumnElement[bool]) -> StaffRequest | None:
        statement = within(select(StaffRequestRow).where(wanted), StaffRequestRow, reach)
        row = self._database.scalars(
            statement.with_for_update().execution_options(populate_existing=True)
        ).one_or_none()
        return _to_request(row) if row else None

    def save(self, request: StaffRequest, expected_version: int) -> None:
        update_versioned(
            self._database,
            StaffRequestRow,
            request.id,
            reach=Scope.organisation(request.organisation_id),
            expected_version=expected_version,
            new_version=request.version,
            values={
                "status": request.status.value,
                "member_id": request.member_id,
                "decided_by": request.decided_by,
                "decided_at": request.decided_at,
                "updated_at": request.updated_at,
            },
        )


def _to_request(row: StaffRequestRow) -> StaffRequest:
    about: NewColleague | PresentRole
    if row.phone is not None:
        about = NewColleague(row.full_name or "", row.phone)
    elif row.member_id is not None and row.member_version is not None:
        about = PresentRole(row.member_id, row.member_version)
    else:
        raise ValueError("a staff request names a person")
    return StaffRequest(
        id=row.id,
        organisation_id=row.organisation_id,
        about=about,
        role=Role(row.role),
        reason=row.reason,
        requested_by=row.requested_by,
        status=StaffRequestStatus(row.status),
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        member_id=row.member_id,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class StaffRulesFromSettings:
    def __init__(self, database: Database, still_holds: Callable[[UUID, Permission], bool]) -> None:
        self._values = SqlSettingValues(database)
        self._still_holds = still_holds

    def fresh_for(self, now: datetime) -> timedelta:
        return timedelta(minutes=self._values.value(STAFF_FRESH_MINUTES, now))

    def request_valid_for(self, now: datetime) -> timedelta:
        return timedelta(hours=self._values.value(APPROVALS_VALID_HOURS, now))

    def still_manages(self, person_id: UUID) -> bool:
        return self._still_holds(person_id, Permission.STAFF_MANAGE)

    def still_approves(self, person_id: UUID) -> bool:
        return self._still_holds(person_id, Permission.STAFF_APPROVE)

    def invitation_valid_for(self, now: datetime) -> timedelta:
        return timedelta(days=self._values.value(INVITATIONS_VALID_DAYS, now))
