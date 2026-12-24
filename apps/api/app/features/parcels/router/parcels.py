from typing import Annotated, Any, get_args
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import AwareDatetime, Field, model_validator

from app.features.parcels.commands.booking import BookParcel
from app.features.parcels.commands.changes import CancelParcel, RequestReturn
from app.features.parcels.domain.facts import CancelReason
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.values import Destination, DestinationKind
from app.features.parcels.queries import ParcelFilter
from app.features.parcels.router.fields import (
    Amount,
    Description,
    Email,
    Grams,
    Millimetres,
    Name,
    Note,
    SearchText,
    Version,
)
from app.features.parcels.router.recipients import PhoneRequest
from app.features.parcels.router.views import (
    BookingReceipt,
    ParcelPage,
    ParcelStanding,
    ParcelView,
    booking_receipt,
    parcel_answer,
)
from app.features.parcels.wiring import (
    ParcelPartners,
    book_parcel,
    cancel_parcel,
    parcel_queries,
    request_return,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.writes import Latest, SignedInWrites, Writes
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork
from easylocker_rules.custody import ParcelState

router = APIRouter(prefix="/parcels", tags=["parcels"])


def connected_partners(request: Request) -> ParcelPartners:
    partners: ParcelPartners = request.app.state.parcel_partners
    return partners


Partners = Annotated[ParcelPartners, Depends(connected_partners)]


class DestinationRequest(RequestModel):
    """A door takes address_id. A point or a locker takes location_id."""

    kind: DestinationKind
    location_id: UUID | None = None
    address_id: UUID | None = None

    @model_validator(mode="after")
    def require_one_place(self) -> "DestinationRequest":
        wanted, other = self.location_id, self.address_id
        if self.kind == "DOOR":
            wanted, other = other, wanted
        if wanted is None or other is not None:
            raise ValueError("send address_id for a door, location_id for a point or a locker")
        return self

    def value(self) -> Destination:
        return Destination(
            self.kind,
            str(self.location_id) if self.location_id else None,
            str(self.address_id) if self.address_id else None,
        )


class RecipientRequest(RequestModel):
    name: Name
    phone: PhoneRequest
    email: Email | None = None


class SizeRequest(RequestModel):
    length_mm: Millimetres
    width_mm: Millimetres
    height_mm: Millimetres
    weight_g: Grams


class NewBooking(RequestModel):
    quote_id: UUID
    option_id: Annotated[str, Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]
    destination: DestinationRequest
    recipient: RecipientRequest
    size: SizeRequest
    contents: Description
    declared_value: Amount | None = None
    accepts_prohibited_items_rule: Annotated[bool, Field(strict=True)]
    pay_on_delivery: Amount

    def command(self) -> BookParcel:
        return BookParcel(
            quote_id=self.quote_id,
            option_id=self.option_id,
            destination=self.destination.value(),
            recipient_name=self.recipient.name,
            phone=self.recipient.phone.number,
            phone_confirmation=self.recipient.phone.confirmation,
            email=self.recipient.email,
            **self.size.model_dump(),
            contents=self.contents,
            declared_value=self.declared_value,
            accepts_prohibited_items_rule=self.accepts_prohibited_items_rule,
            pay_on_delivery=self.pay_on_delivery,
            booked_via="PORTAL",
        )


class Cancellation(RequestModel):
    version: Version
    reason: CancelReason
    note: Note = ""


class ReturnRequest(RequestModel):
    version: Version


def parcel_filter(
    search: Annotated[SearchText | None, Query()] = None,
    status: Annotated[list[ParcelState], Query(max_length=len(get_args(ParcelState)))] = [],  # noqa: B006
    destination_kind: Annotated[list[DestinationKind], Query(max_length=3)] = [],  # noqa: B006
    booked_from: Annotated[AwareDatetime | None, Query()] = None,
    booked_before: Annotated[AwareDatetime | None, Query()] = None,
    needs_attention: Annotated[bool, Query()] = False,
) -> ParcelFilter:
    return ParcelFilter(
        (search or "").strip() or None,
        status,
        destination_kind,
        booked_from,
        booked_before,
        needs_attention,
    )


@router.get("", response_model=ParcelPage, dependencies=[requires(Permission.PARCELS_READ)])
def list_parcels(
    reads: SignedInReads,
    partners: Partners,
    paging: Paging,
    wanted: Annotated[ParcelFilter, Depends(parcel_filter)],
) -> Any:
    """Newest first. `search` takes a tracking number, a phone number, its last four digits, or
    words of the recipient's name."""
    actor = reads.context.actor
    return reads.run(
        lambda session: parcel_queries(session, partners).page(actor, wanted, paging),
        view=ParcelPage,
    )


@router.get(
    "/{parcel_id}", response_model=ParcelView, dependencies=[requires(Permission.PARCELS_READ)]
)
def read_parcel(parcel_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: parcel_answer(parcel_queries(session, partners).one(actor, parcel_id)),
        view=ParcelView,
    )


@router.post(
    "",
    status_code=201,
    response_model=BookingReceipt,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def book(sent: NewBooking, writes: SignedInWrites, partners: Partners) -> Any:
    """Refused with `price_changed` when the price moved: `details` then holds the new quote_id
    and option_id, and the amounts before and after. Refused with `recipient_must_prepay` when
    the recipient may not pay on delivery."""
    command = sent.command()
    return writes.run(
        lambda uow: booking_receipt(book_parcel(uow, partners).handle(command)),
        permit=lambda uow: book_parcel(uow, partners).permit(),
        view=BookingReceipt,
        status_code=201,
    )


def _latest(writes: Writes, partners: ParcelPartners, parcel_id: UUID) -> Latest:
    actor = writes.context.actor
    return Latest(
        Subject("parcel", parcel_id),
        lambda session: parcel_answer(parcel_queries(session, partners).one(actor, parcel_id)),
    )


def _standing(uow: UnitOfWork, partners: ParcelPartners, parcel: Parcel) -> dict[str, Any]:
    queries = parcel_queries(uow.session, partners)
    return parcel_answer(queries.one(uow.context.actor, UUID(parcel.id)))


@router.post(
    "/{parcel_id}/cancel",
    response_model=ParcelStanding,
    dependencies=[requires(Permission.PARCELS_CANCEL)],
)
def cancel(parcel_id: UUID, sent: Cancellation, writes: SignedInWrites, partners: Partners) -> Any:
    """Only before collection."""
    command = CancelParcel(parcel_id, sent.version, sent.reason, sent.note)
    return writes.run(
        lambda uow: _standing(uow, partners, cancel_parcel(uow).handle(command)),
        permit=lambda uow: cancel_parcel(uow).permit(parcel_id),
        view=ParcelStanding,
        latest=_latest(writes, partners, parcel_id),
    )


@router.post(
    "/{parcel_id}/return",
    response_model=ParcelStanding,
    dependencies=[requires(Permission.PARCELS_RETURN)],
)
def ask_for_return(
    parcel_id: UUID, sent: ReturnRequest, writes: SignedInWrites, partners: Partners
) -> Any:
    """The server decides from its own facts whether a return is possible, and why."""
    command = RequestReturn(parcel_id, sent.version)
    return writes.run(
        lambda uow: _standing(uow, partners, request_return(uow, partners).handle(command)),
        permit=lambda uow: request_return(uow, partners).permit(parcel_id),
        view=ParcelStanding,
        latest=_latest(writes, partners, parcel_id),
    )
