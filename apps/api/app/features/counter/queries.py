from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.counter.domain import CounterPlace, CounterReport, plain
from app.features.counter.policy import CounterPolicy
from app.features.counter.ports import Shelves, Shops
from app.features.counter.tables import CounterReportRow, to_report
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.reference import reference_for
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within


@dataclass(frozen=True)
class Whoever:
    id: UUID
    first_name: str = field(repr=False)


@dataclass(frozen=True)
class LeavesWith:
    """The next to carry it, as planned. Who really takes it is what custody says."""

    rider: Whoever | None
    carrier: str | None


@dataclass(frozen=True)
class GoesTo:
    kind: Literal["POINT", "LOCKER", "DOOR", "SELLER"]
    name: str | None


@dataclass(frozen=True)
class Owed:
    """said_paid_at is there while the buyer's word waits for the seller."""

    amount: Decimal
    currency: str
    said_paid_at: datetime | None = None


@dataclass(frozen=True)
class Collects:
    """Whom the buyer named instead of themselves, and when."""

    name: str = field(repr=False)
    since: datetime


@dataclass(frozen=True)
class KnownParcel:
    """What a shop may know. stay_id is the hand-off that brought it in, None on its way."""

    id: UUID
    created_at: datetime
    tracking_number: str
    first_name: str = field(repr=False)
    buyer_key: UUID
    contents: str | None = field(repr=False)
    last_day: datetime | None
    is_evidence: bool
    is_sealed: bool
    pay_on_delivery: Owed | None
    goes_to: GoesTo | None
    leaves_with: LeavesWith | None
    collector: Collects | None
    stay_id: UUID | None


class ListedParcels(Protocol):
    def page(
        self, location_id: UUID, place: CounterPlace, request: PageRequest
    ) -> Page[KnownParcel]: ...


class Searches(Protocol):
    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, UUID]:
        """The open search for each of these parcels that has one."""


@dataclass(frozen=True)
class CounterCard:
    parcel_id: UUID
    tracking_number: str
    first_name: str = field(repr=False)
    buyer_key: UUID
    contents: str | None = field(repr=False)
    place: CounterPlace
    shelf: str | None
    last_day: datetime | None
    is_evidence: bool
    is_sealed: bool
    pay_on_delivery: Owed | None
    goes_to: GoesTo | None
    leaves_with: LeavesWith | None
    collector: Collects | None
    search_number: str | None
    created_at: datetime

    @property
    def id(self) -> UUID:
        return self.parcel_id


@dataclass(frozen=True)
class ReportFilter:
    number: str | None = None
    exception_id: UUID | None = None
    parcel_id: UUID | None = None


class CounterQueries:
    def __init__(
        self,
        policy: CounterPolicy,
        shops: Shops,
        parcels: ListedParcels,
        shelves: Shelves,
        searches: Searches,
    ) -> None:
        self._policy = policy
        self._shops = shops
        self._parcels = parcels
        self._shelves = shelves
        self._searches = searches

    def page(
        self, actor: Actor, location_id: UUID, place: CounterPlace, request: PageRequest
    ) -> Page[CounterCard]:
        """Newest booking first. Who collects for a buyer is for the people at the counter, and not
        for our own staff."""
        scope = self._policy.serve(actor)
        if not self._shops.is_within(scope, location_id):
            raise NotFound("There is no such place.")
        found = self._parcels.page(location_id, place, request)
        ids = [parcel.id for parcel in found.items]
        shelves, searches = self._shelves.of(ids), self._searches.of(ids)

        def card(parcel: KnownParcel) -> CounterCard:
            shelf, search = shelves.get(parcel.id), searches.get(parcel.id)
            is_this_stay = shelf is not None and shelf.stay_id == parcel.stay_id
            return CounterCard(
                parcel_id=parcel.id,
                tracking_number=parcel.tracking_number,
                first_name=parcel.first_name,
                buyer_key=parcel.buyer_key,
                contents=parcel.contents,
                place=place,
                shelf=shelf.name if shelf is not None and is_this_stay else None,
                last_day=parcel.last_day,
                is_evidence=parcel.is_evidence,
                is_sealed=parcel.is_sealed,
                pay_on_delivery=parcel.pay_on_delivery,
                goes_to=parcel.goes_to,
                leaves_with=parcel.leaves_with,
                collector=None if scope.everything else parcel.collector,
                search_number=reference_for(str(search)) if search else None,
                created_at=parcel.created_at,
            )

        return Page([card(parcel) for parcel in found.items], found.next_cursor)


class ReportQueries:
    def __init__(self, session: Session, policy: CounterPolicy) -> None:
        self._session = session
        self._policy = policy

    def page(self, actor: Actor, wanted: ReportFilter, request: PageRequest) -> Page[CounterReport]:
        self._policy.read_reports(actor)
        row = CounterReportRow
        statement = within(select(row), row, Scope.all_organisations())
        if wanted.number is not None:
            statement = statement.where(row.number == plain(wanted.number))
        if wanted.exception_id is not None:
            statement = statement.where(row.exception_id == wanted.exception_id)
        if wanted.parcel_id is not None:
            statement = statement.where(row.parcel_id == wanted.parcel_id)
        found = fetch_page(
            self._session, statement, request, created_at=row.created_at, row_id=row.id
        )
        return Page([to_report(item) for item in found.items], found.next_cursor)
