from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.approvals.domain import ApprovalKind, ApprovalStatus
from app.features.approvals.policy import ApprovalPolicy
from app.features.approvals.tables import ApprovalRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import within


@dataclass(frozen=True)
class ApprovalCard:
    id: UUID
    version: int
    kind: str
    subject_id: UUID
    reason: str = field(repr=False)
    status: str
    requested_by: UUID
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None
    used_at: datetime | None


class ApprovalQueries:
    """A kind the person may not decide about is reported as missing."""

    def __init__(self, session: Session, policy: ApprovalPolicy) -> None:
        self._session = session
        self._policy = policy

    def one(self, actor: Actor, approval_id: UUID, now: datetime) -> ApprovalCard:
        mine = ApprovalRow.kind.in_(self._kinds(actor))
        statement = within(select(ApprovalRow), ApprovalRow, mine).where(
            ApprovalRow.id == approval_id
        )
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Approval not found.")
        return _card(row, now)

    def page(
        self,
        actor: Actor,
        status: ApprovalStatus | None,
        kind: ApprovalKind | None,
        request: PageRequest,
        now: datetime,
    ) -> Page[ApprovalCard]:
        """Newest first. Filtered by the status as it is stored."""
        mine = ApprovalRow.kind.in_(self._kinds(actor))
        statement = within(select(ApprovalRow), ApprovalRow, mine)
        if status is not None:
            statement = statement.where(ApprovalRow.status == status.value)
        if kind is not None:
            statement = statement.where(ApprovalRow.kind == kind.value)
        found = fetch_page(
            self._session,
            statement,
            request,
            created_at=ApprovalRow.created_at,
            row_id=ApprovalRow.id,
        )
        return Page([_card(row, now) for row in found.items], found.next_cursor)

    def _kinds(self, actor: Actor) -> list[str]:
        return [kind.value for kind in self._policy.kinds(actor)]


def _card(row: ApprovalRow, now: datetime) -> ApprovalCard:
    """A request nobody decided in time is shown as lapsed, also before it is asked for again."""
    overdue = row.status == ApprovalStatus.OPEN.value and row.expires_at <= now
    return ApprovalCard(
        id=row.id,
        version=row.version,
        kind=row.kind,
        subject_id=row.subject_id,
        reason=row.reason,
        status=ApprovalStatus.LAPSED.value if overdue else row.status,
        requested_by=row.requested_by,
        created_at=row.created_at,
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        used_at=row.used_at,
    )
