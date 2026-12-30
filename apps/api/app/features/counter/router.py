from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_serializer

from app.features.counter.commands import PutOnShelf, SayFound, SaySomething
from app.features.counter.domain import CounterPlace, Said
from app.features.counter.queries import ReportFilter
from app.features.counter.wiring import (
    CounterPeers,
    counter_commands,
    counter_queries,
    report_queries,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.looks import CountedNames
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import SignedInWrites
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["counter"])


def get_peers(request: Request) -> CounterPeers:
    peers: CounterPeers = request.app.state.counter_peers
    return peers


Peers = Annotated[CounterPeers, Depends(get_peers)]


def _trimmed(value: Any) -> Any:
    return value.strip() if isinstance(value, str) else value


class WhoeverView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str


class LeavesWithView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rider: WhoeverView | None
    carrier: str | None


class GoesToView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: Literal["POINT", "LOCKER", "DOOR", "SELLER"]
    name: str | None = Field(description="Of a door only the area.")


class OwedView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    amount: Decimal
    currency: str
    said_paid_at: datetime | None = Field(
        description="When the buyer said that they paid, here or on their own page. Set while the"
        " seller has not answered. It lets nothing out: only the seller's answer brings the code."
    )

    @field_serializer("amount")
    def _as_text(self, amount: Decimal) -> str:
        return f"{amount:.2f}"


class CollectorView(BaseModel):
    """Whom the buyer lets collect. The code is what opens the parcel, whoever brings it, and the
    buyer may still come themselves. The place compares the name with an ID and writes no number
    of it down."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    since: datetime


class CounterParcelItem(BaseModel):
    """A parcel as the people of a shop see it: a first name, never a number."""

    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    tracking_number: str
    first_name: str
    buyer_key: UUID = Field(
        description="The same for all parcels of one buyer on this list. It says nothing else."
    )
    contents: str | None = Field(
        description="Only while this place has to look into it before it is sealed."
    )
    place: CounterPlace
    shelf: str | None
    last_day: datetime | None = Field(
        description="Null when nobody has to collect it here, or while its time stands still."
    )
    is_evidence: bool = Field(description="It was put back, and stays until somebody has decided.")
    is_sealed: bool = Field(description="It may not be opened before it is paid.")
    pay_on_delivery: OwedView | None = Field(
        description="What the buyer still has to pay the seller, before the code."
    )
    goes_to: GoesToView | None = Field(description="Null when it is collected here.")
    leaves_with: LeavesWithView | None = Field(description="Who is to fetch it next, as planned.")
    collector: CollectorView | None = Field(
        description="Only for the people of the place that has it now and gives it to its buyer."
    )
    search_number: str | None = Field(description="Somebody of this place cannot find it.")
    created_at: datetime


class CounterParcelPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[CounterParcelItem]
    next_cursor: str | None


ShelfName = Annotated[str, BeforeValidator(_trimmed), Field(min_length=1, max_length=24)]
Words = Annotated[str, BeforeValidator(_trimmed), Field(min_length=1, max_length=1000)]


class ShelfRequest(RequestModel):
    shelf: ShelfName | None = Field(description="As the shop calls it. Null when it is on none.")


class ShelfView(ReadView):
    parcel_id: UUID
    shelf: str | None


class ReportRequest(RequestModel):
    parcel_id: UUID
    what: Said
    words: Words | None = None


class ReportNumberView(ReadView):
    """Staff have it. Nobody has decided anything yet."""

    parcel_id: UUID
    number: str = Field(description="To quote to support. The same while the case is open.")


class FoundRequest(RequestModel):
    pass


class FoundView(ReadView):
    parcel_id: UUID


class CounterReportItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: str
    exception_id: UUID
    parcel_id: UUID
    location_id: UUID
    what: Said
    words: str | None
    said_by: UUID
    created_at: datetime


class CounterReportPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[CounterReportItem]
    next_cursor: str | None


SERVES = [requires(Permission.LOCATIONS_OPERATE)]


@router.get(
    "/locations/{location_id}/parcels",
    response_model=CounterParcelPage,
    dependencies=SERVES,
)
def list_parcels_at_place(
    location_id: UUID,
    place: CounterPlace,
    reads: SignedInReads,
    paging: Paging,
    peers: Peers,
    names: CountedNames,
) -> Any:
    """`HERE` is what the place has by the record. `EXPECTED` is on its way to be collected here,
    or is to be dropped off here by its seller."""
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> Any:
        page = counter_queries(session, peers, now).page(
            actor, location_id, place, names.page(paging)
        )
        names.count([item.parcel_id for item in page.items])
        return page

    with names:
        return reads.run(found, view=CounterParcelPage)


@router.put(
    "/locations/{location_id}/parcels/{parcel_id}/shelf",
    response_model=ShelfView,
    dependencies=SERVES,
)
def put_on_shelf(
    location_id: UUID, parcel_id: UUID, sent: ShelfRequest, writes: SignedInWrites, peers: Peers
) -> Any:
    """The last word wins. It is forgotten when the parcel leaves."""

    def put(uow: UnitOfWork) -> dict[str, Any]:
        command = PutOnShelf(location_id, parcel_id, sent.shelf)
        counter_commands(uow, peers).shelve(command)
        return {"parcel_id": parcel_id, "shelf": sent.shelf}

    return writes.run(
        put, permit=lambda uow: counter_commands(uow, peers).permit(location_id), view=ShelfView
    )


@router.post(
    "/locations/{location_id}/reports", response_model=ReportNumberView, dependencies=SERVES
)
def say_something(
    location_id: UUID, sent: ReportRequest, writes: SignedInWrites, peers: Peers
) -> Any:
    """`NOT_FOUND` is for a parcel that is here by the record. The buyer's last day waits while it
    is searched for. The others also reach staff after the parcel was handed over."""

    def say(uow: UnitOfWork) -> dict[str, Any]:
        command = SaySomething(location_id, sent.parcel_id, sent.what, sent.words)
        report = counter_commands(uow, peers).say(command)
        return {"parcel_id": report.parcel_id, "number": report.number}

    return writes.run(
        say,
        permit=lambda uow: counter_commands(uow, peers).permit(location_id),
        view=ReportNumberView,
    )


@router.post(
    "/locations/{location_id}/parcels/{parcel_id}/found",
    response_model=FoundView,
    dependencies=SERVES,
)
def say_found(
    location_id: UUID, parcel_id: UUID, sent: FoundRequest, writes: SignedInWrites, peers: Peers
) -> Any:
    """Ends the search, and leaves the buyer enough time to come."""

    def found(uow: UnitOfWork) -> dict[str, Any]:
        counter_commands(uow, peers).found(SayFound(location_id, parcel_id))
        return {"parcel_id": parcel_id}

    return writes.run(
        found, permit=lambda uow: counter_commands(uow, peers).permit(location_id), view=FoundView
    )


@router.get(
    "/counter-reports",
    response_model=CounterReportPage,
    dependencies=[requires(Permission.CUSTODY_EXCEPTIONS_READ)],
)
def list_counter_reports(
    reads: SignedInReads,
    paging: Paging,
    names: CountedNames,
    number: Annotated[str | None, Query(max_length=20)] = None,
    exception_id: UUID | None = None,
    parcel_id: UUID | None = None,
) -> Any:
    """What shops said, in their own words, for the staff who look at the case."""
    actor, wanted = reads.context.actor, ReportFilter(number, exception_id, parcel_id)

    def found(session: Any) -> Any:
        page = report_queries(session).page(actor, wanted, names.page(paging))
        names.count([item.parcel_id for item in page.items])
        return page

    with names:
        return reads.run(found, view=CounterReportPage)
