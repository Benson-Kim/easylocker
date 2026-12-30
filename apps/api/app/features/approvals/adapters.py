from collections.abc import Collection, Sequence
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.approvals.domain import Approval, ApprovalKind, ApprovalStatus
from app.features.approvals.tables import ApprovalRow
from app.features.settings.queries import APPROVALS_VALID_HOURS, SqlSettingValues
from app.shared.access import Permission
from app.shared.errors import Conflict
from app.shared.standing import StillHold
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


class SqlApprovals:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, approval: Approval) -> None:
        row = ApprovalRow(
            id=approval.id,
            kind=approval.kind.value,
            subject_id=approval.subject_id,
            reason=approval.reason,
            requested_by=approval.requested_by,
            status=approval.status.value,
            expires_at=approval.expires_at,
            version=approval.version,
            created_at=approval.created_at,
            updated_at=approval.updated_at,
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise Conflict(
                "Someone already asked for this. Approve or decline that request.",
                code="approval_already_requested",
            ) from None

    def find(self, kinds: Collection[ApprovalKind], approval_id: UUID) -> Approval | None:
        reach = ApprovalRow.kind.in_([kind.value for kind in kinds])
        return self._one(and_(reach, ApprovalRow.id == approval_id))

    def open_for(self, kind: ApprovalKind, subject_id: UUID) -> Approval | None:
        return self._one(
            and_(
                ApprovalRow.kind == kind.value,
                ApprovalRow.subject_id == subject_id,
                ApprovalRow.status == ApprovalStatus.OPEN.value,
            )
        )

    def given_for(self, kind: ApprovalKind, subject_id: UUID) -> Sequence[Approval]:
        given = and_(
            ApprovalRow.kind == kind.value,
            ApprovalRow.subject_id == subject_id,
            ApprovalRow.status == ApprovalStatus.APPROVED.value,
        )
        rows = self._session.scalars(
            within(select(ApprovalRow), ApprovalRow, given)
            .order_by(ApprovalRow.created_at.desc(), ApprovalRow.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return [_to_approval(row) for row in rows]

    def save(self, approval: Approval, expected_version: int) -> None:
        update_versioned(
            self._session,
            ApprovalRow,
            approval.id,
            reach=ApprovalRow.id == approval.id,
            expected_version=expected_version,
            new_version=approval.version,
            values={
                "status": approval.status.value,
                "decided_by": approval.decided_by,
                "decided_at": approval.decided_at,
                "used_at": approval.used_at,
                "updated_at": approval.updated_at,
            },
        )

    def _one(self, wanted: ColumnElement[bool]) -> Approval | None:
        statement = within(select(ApprovalRow), ApprovalRow, wanted)
        row = self._session.scalars(
            statement.with_for_update().execution_options(populate_existing=True)
        ).one_or_none()
        return _to_approval(row) if row else None


def _to_approval(row: ApprovalRow) -> Approval:
    return Approval(
        id=row.id,
        kind=ApprovalKind(row.kind),
        subject_id=row.subject_id,
        reason=row.reason,
        requested_by=row.requested_by,
        status=ApprovalStatus(row.status),
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        used_at=row.used_at,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class StandingNow:
    def __init__(self, session: Session, still_hold: StillHold) -> None:
        self._session = session
        self._still_hold = still_hold

    def still_may(self, people: Collection[UUID], permission: Permission) -> bool:
        return self._still_hold(self._session, people, permission)


class ValidForFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, now: datetime) -> timedelta:
        return timedelta(hours=self._values.value(APPROVALS_VALID_HOURS, now))
