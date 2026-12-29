from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.features.approvals.domain import ApprovalKind, ApprovalStatus
from app.features.approvals.policy import ApprovalPolicy
from app.features.approvals.tables import ApprovalRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.standing import NamesOf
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
    requested_by_name: str | None
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_by_name: str | None
    decided_at: datetime | None
    used_at: datetime | None


class ApprovalQueries:
    """A kind the person may not decide about is reported as missing."""

    def __init__(self, session: Session, policy: ApprovalPolicy, names_of: NamesOf) -> None:
        self._session = session
        self._names_of = names_of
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
        return self._cards([row], now)[0]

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
        return Page(self._cards(found.items, now), found.next_cursor)

    def _kinds(self, actor: Actor) -> list[str]:
        return [kind.value for kind in self._policy.kinds(actor)]

    def _cards(self, rows: Sequence[ApprovalRow], now: datetime) -> list[ApprovalCard]:
        people = {row.requested_by for row in rows} | {row.decided_by for row in rows}
        names = self._names_of(self._session, [one for one in people if one is not None])
        return [_card(row, now, names) for row in rows]


def _card(row: ApprovalRow, now: datetime, names: Mapping[UUID, str]) -> ApprovalCard:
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
        requested_by_name=names.get(row.requested_by),
        created_at=row.created_at,
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_by_name=names.get(row.decided_by) if row.decided_by else None,
        decided_at=row.decided_at,
        used_at=row.used_at,
    )


def people_who_agreed(session: Session, kind: ApprovalKind, subject_id: UUID) -> set[UUID]:
    """Who asked for the step that was taken, and who approved it."""
    row = ApprovalRow
    used = and_(
        row.kind == kind.value,
        row.subject_id == subject_id,
        row.status == ApprovalStatus.USED.value,
    )
    found = session.execute(within(select(row.requested_by, row.decided_by), row, used))
    return {person for people in found for person in people if person is not None}
