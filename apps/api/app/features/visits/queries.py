from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, or_, select, true
from sqlalchemy.orm import Session

from app.features.visits.domain import Pay
from app.features.visits.policy import Reach, VisitPolicy
from app.features.visits.tables import DoorVisitRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import within


@dataclass(frozen=True)
class VisitFilter:
    parcel_id: UUID | None = None
    pay: Pay | None = None


@dataclass(frozen=True)
class VisitCard:
    """A seller gets None for whatever is between the rider and those who pay them."""

    id: UUID
    version: int
    parcel_id: UUID
    visit_id: UUID | None
    reason: str
    left_because: str | None
    arrived_at: datetime | None
    ended_at: datetime
    created_at: datetime
    waited_ms: int | None
    calls: int | None
    call_results: Sequence[str]
    distance_m: int | None
    accuracy_m: int | None
    evidence: Sequence[Any]
    tries: str
    rider_id: UUID | None
    pay: str | None
    paid_with: UUID | None
    missing: Sequence[str] | None
    decided_at: datetime | None
    decided_because: str | None = field(repr=False)


class VisitQueries:
    def __init__(self, session: Session, policy: VisitPolicy) -> None:
        self._session = session
        self._policy = policy

    def page(self, actor: Actor, wanted: VisitFilter, request: PageRequest) -> Page[VisitCard]:
        """Newest first, by when the server heard of them."""
        reach, row = self._policy.read(actor), DoorVisitRow
        statement = within(select(row), row, _within(reach))
        if wanted.parcel_id is not None:
            statement = statement.where(row.parcel_id == wanted.parcel_id)
        if wanted.pay is not None:
            statement = statement.where(row.pay == wanted.pay.value, _with_pay(reach))
        found = fetch_page(
            self._session, statement, request, created_at=row.created_at, row_id=row.id
        )
        return Page([_card(item, reach) for item in found.items], found.next_cursor)

    def one(self, actor: Actor, visit_id: UUID) -> VisitCard:
        reach, row = self._policy.read(actor), DoorVisitRow
        statement = within(select(row).where(row.id == visit_id), row, _within(reach))
        found = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if found is None:
            raise NotFound("Visit not found.")
        return _card(found, reach)


def _with_pay(reach: Reach) -> ColumnElement[bool]:
    row = DoorVisitRow
    if reach.everything:
        return true()
    return or_(row.rider_id == reach.rider_id, row.carrier_organisation_id == reach.carrier_id)


def _within(reach: Reach) -> ColumnElement[bool]:
    return or_(_with_pay(reach), DoorVisitRow.seller_organisation_id == reach.seller_id)


def _card(row: DoorVisitRow, reach: Reach) -> VisitCard:
    shows_pay = (
        reach.everything
        or row.rider_id == reach.rider_id
        or row.carrier_organisation_id == reach.carrier_id
    )
    says_more = row.waited_ms is not None
    return VisitCard(
        id=row.id,
        version=row.version,
        parcel_id=row.parcel_id,
        visit_id=row.visit_id,
        reason=row.reason,
        left_because=row.left_because,
        arrived_at=row.arrived_at,
        ended_at=row.ended_at,
        created_at=row.created_at,
        waited_ms=row.waited_ms,
        calls=len(row.calls) if says_more else None,
        call_results=[call["result"] for call in row.calls],
        distance_m=row.distance_m,
        accuracy_m=row.accuracy_m,
        evidence=row.evidence,
        tries=row.tries,
        rider_id=row.rider_id if shows_pay else None,
        pay=row.pay if shows_pay else None,
        paid_with=row.paid_with if shows_pay else None,
        missing=row.missing if shows_pay else None,
        decided_at=row.decided_at,
        decided_because=row.decided_because if shows_pay else None,
    )
