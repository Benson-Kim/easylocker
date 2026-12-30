from typing import Annotated, Any, Literal, get_args
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import AwareDatetime, Field, model_validator

from app.features.parcels.commands.booking import BookParcel
from app.features.parcels.commands.changes import CancelParcel, CorrectPhone, RequestReturn
from app.features.parcels.commands.dispatching import GiveToRider
from app.features.parcels.commands.redirecting import CollectHere
from app.features.parcels.commands.throttle import BookingThrottle
from app.features.parcels.domain.facts import CancelReason, StaffReason
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.refused_goods import RefusedGoods, RefusedGoodsAnswer
from app.features.parcels.domain.sealed_goods import SealedGoods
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
from app.features.parcels.router.partners import Partners
from app.features.parcels.router.recipients import PhoneRequest
from app.features.parcels.router.views import (
    BookingReceipt,
    ParcelPage,
    ParcelStanding,
    ParcelView,
    PlaceView,
    RecipientContact,
    booking_receipt,
    parcel_answer,
)
from app.features.parcels.wiring import (
    ParcelPartners,
    book_parcel,
    booking_throttle,
    cancel_parcel,
    collect_here,
    correct_phone,
    dispatch,
    parcel_queries,
    request_return,
    secure_place,
    seller_did_not_ask,
    show_contact,
    show_parcel,
    show_parcels,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import CurrentKernel, Paging, RequestModel
from app.shared.http.looks import COUNTED_NUMBER, COUNTED_PARCEL, CountedNames
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites, Writes
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork
from easylocker_rules.custody import ParcelState

router = APIRouter(prefix="/parcels", tags=["parcels"])


def current_throttle(request: Request) -> BookingThrottle:
    return booking_throttle(request.app.state.rate_limiter)


Throttle = Annotated[BookingThrottle, Depends(current_throttle)]


class PhoneCorrection(RequestModel):
    version: Version
    phone: PhoneRequest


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


class RefusedGoodsRequest(RequestModel):
    """The seller's answer to the list from /refused-goods. contains is empty when the parcel
    holds none of it."""

    list_version: Annotated[int, Field(ge=1, le=1_000_000, strict=True)]
    contains: Annotated[list[RefusedGoods], Field(max_length=20)]


class NewBooking(RequestModel):
    quote_id: UUID
    option_id: Annotated[str, Field(min_length=1, max_length=2600, pattern=r"^[A-Za-z0-9_-]+$")]
    destination: DestinationRequest
    recipient: RecipientRequest
    size: SizeRequest
    contents: Description
    declared_value: Amount | None = None
    refused_goods: RefusedGoodsRequest
    drop_off_location_id: UUID | None = Field(
        default=None, description="A staffed point where you hand the parcel over yourself."
    )
    accepts_prohibited_items_rule: Annotated[bool, Field(strict=True)]
    pay_on_delivery: Amount
    sealed_goods: SealedGoods | None = Field(
        default=None,
        description="Only for goods that nobody can use once they were opened. The recipient is"
        " told now that they cannot look inside before they pay. Everybody else can.",
    )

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
            refused_goods=RefusedGoodsAnswer.of(
                self.refused_goods.list_version, self.refused_goods.contains
            ),
            drop_off_location_id=self.drop_off_location_id,
            sealed_goods=self.sealed_goods,
        )


WillPayBack = Annotated[
    bool,
    Field(
        description="The seller promises to send the recipient's money back. Needed when they have"
        " it: the platform never does, so it cannot pay it back."
    ),
]


class Cancellation(RequestModel):
    version: Version
    reason: CancelReason
    note: Note = ""
    will_pay_back: WillPayBack = False


class ReturnRequest(RequestModel):
    version: Version
    will_pay_back: WillPayBack = False
    staff_reason: StaffReason | None = Field(
        default=None, description="Why our own staff send it back. They have to give one."
    )


class CollectionHere(RequestModel):
    version: Version
    recipient_agreed: Literal[True] = Field(
        description="You asked the recipient on the number we have, and they said yes."
    )


class RiderChoice(RequestModel):
    version: Version
    rider_id: UUID = Field(description="The person's id. They must ride for an active carrier.")


def parcel_filter(
    search: Annotated[SearchText | None, Query()] = None,
    status: Annotated[list[ParcelState], Query(max_length=len(get_args(ParcelState)))] = [],  # noqa: B006
    destination_kind: Annotated[list[DestinationKind], Query(max_length=3)] = [],  # noqa: B006
    booked_from: Annotated[AwareDatetime | None, Query()] = None,
    booked_before: Annotated[AwareDatetime | None, Query()] = None,
    needs_attention: Annotated[bool, Query()] = False,
    held_by_rider: Annotated[
        UUID | None, Query(description="What this rider has now, by the record.")
    ] = None,
) -> ParcelFilter:
    return ParcelFilter(
        (search or "").strip() or None,
        status,
        destination_kind,
        booked_from,
        booked_before,
        needs_attention,
        held_by_rider,
    )


def _takes_pay_on_delivery(uow: UnitOfWork, partners: ParcelPartners) -> bool:
    queries = parcel_queries(uow.session, partners, uow.context.now())
    return queries.takes_pay_on_delivery(uow.context.actor)


@router.get(
    "",
    response_model=ParcelPage,
    dependencies=[requires(Permission.PARCELS_READ)],
)
def list_parcels(
    reads: SignedInReads,
    partners: Partners,
    paging: Paging,
    wanted: Annotated[ParcelFilter, Depends(parcel_filter)],
    names: CountedNames,
) -> Any:
    """Newest first. `search` takes a tracking number, a phone number, its last four digits, or
    words of the recipient's name. Our own staff get at most 25 to a page, and each name counts:
    `too_many_parcels` says when they may go on."""

    def found(uow: UnitOfWork) -> dict[str, Any]:
        page = show_parcels(uow, partners, wanted, names.page(paging))
        names.count([item.id for item in page.items], wanted.search)
        return {
            "items": page.items,
            "next_cursor": page.next_cursor,
            "pay_on_delivery_available": _takes_pay_on_delivery(uow, partners),
        }

    with names:
        return reads.run_recorded(found, view=ParcelPage)


@router.get(
    "/{parcel_id}",
    response_model=ParcelView,
    dependencies=[requires(Permission.PARCELS_READ), COUNTED_PARCEL],
)
def read_parcel(parcel_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    return reads.run_recorded(
        lambda uow: parcel_answer(show_parcel(uow, partners, parcel_id)), view=ParcelView
    )


@router.get(
    "/{parcel_id}/recipient-contact",
    response_model=RecipientContact,
    dependencies=[requires(Permission.PARCELS_READ), COUNTED_NUMBER],
)
def read_recipient_contact(parcel_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    """Ask for it only when somebody wants to call or write. For our own staff each one is written
    down with who saw it and when, and counts: `too_many_parcels` says when they may go on."""
    return reads.run_recorded(
        lambda uow: show_contact(uow, partners, parcel_id), view=RecipientContact
    )


@router.post(
    "",
    status_code=201,
    response_model=BookingReceipt,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def book(
    sent: NewBooking,
    writes: SignedInWrites,
    partners: Partners,
    throttle: Throttle,
    kernel: CurrentKernel,
) -> Any:
    """Refused with `price_changed` when the price moved: `details` then holds the new quote_id
    and option_id, and the amounts before and after. Refused with `recipient_must_prepay` when
    the recipient may not pay on delivery, and with `pay_on_delivery_paused` once a seller was
    told that too often. Refused with `till_needed` when the seller has no
    till or Pochi number on file yet.

    A new seller also hears `daily_parcel_limit`, `declared_value_too_high` and
    `staffed_point_needed`. `details` then holds the limit. `contents_refused` names the
    categories, and `pickup_area_mismatch` the two areas."""
    command = sent.command()
    actor, now = writes.context.actor, writes.context.now()
    rules = kernel.read(lambda session: partners.rules(session, now).of(actor.organisation_id))
    throttle.booking(actor, rules)
    return writes.run(
        lambda uow: booking_receipt(
            book_parcel(uow, partners, throttle).handle(command),
            takes_pay_on_delivery=_takes_pay_on_delivery(uow, partners),
        ),
        permit=lambda uow: book_parcel(uow, partners, throttle).permit(),
        view=BookingReceipt,
        status_code=201,
    )


def _latest(writes: Writes, partners: ParcelPartners, parcel_id: UUID) -> Latest:
    actor, now = writes.context.actor, writes.context.now()
    return Latest(
        Subject("parcel", parcel_id),
        lambda session: parcel_answer(parcel_queries(session, partners, now).one(actor, parcel_id)),
    )


def _standing(uow: UnitOfWork, partners: ParcelPartners, parcel: Parcel) -> dict[str, Any]:
    queries = parcel_queries(uow.session, partners, uow.context.now())
    return parcel_answer(queries.one(uow.context.actor, UUID(parcel.id)))


@router.post(
    "/{parcel_id}/cancel",
    response_model=ParcelStanding,
    dependencies=[requires(Permission.PARCELS_CANCEL)],
)
def cancel(parcel_id: UUID, sent: Cancellation, writes: SignedInWrites, partners: Partners) -> Any:
    """Only before collection. Refused with `pay_back_first` when the recipient has paid already and
    `will_pay_back` is not set. `details.owed` then holds the amount."""
    command = CancelParcel(parcel_id, sent.version, sent.reason, sent.note, sent.will_pay_back)
    return writes.run(
        lambda uow: _standing(uow, partners, cancel_parcel(uow, partners).handle(command)),
        permit=lambda uow: cancel_parcel(uow, partners).permit(parcel_id),
        view=ParcelStanding,
        latest=_latest(writes, partners, parcel_id),
    )


@router.post(
    "/{parcel_id}/recipient-phone",
    response_model=ParcelStanding,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def correct_the_phone(
    parcel_id: UUID, sent: PhoneCorrection, writes: SignedInWrites, partners: Partners
) -> Any:
    """By the seller alone while the parcel is with them. After that 409 `parcel_has_left`: ask at
    `/parcels/{id}/recipient-phone-changes`."""
    command = CorrectPhone(parcel_id, sent.version, sent.phone.entry())
    return writes.run(
        lambda uow: _standing(uow, partners, correct_phone(uow, partners).handle(command)),
        permit=lambda uow: correct_phone(uow, partners).permit(parcel_id),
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
    """The server decides from its own facts whether a return is possible, and why. A seller hears
    `answer_payment_first` while the recipient says that they paid and nobody answered, and
    `pay_back_first` when the money came and `will_pay_back` is not set. Our own staff give
    `staff_reason`, and hear `answer_awaited` while the seller is still being asked."""
    command = RequestReturn(
        parcel_id,
        sent.version,
        sent.will_pay_back,
        sent.staff_reason,
    )
    return writes.run(
        lambda uow: _standing(uow, partners, request_return(uow, partners).handle(command)),
        permit=lambda uow: request_return(uow, partners).permit(parcel_id),
        view=ParcelStanding,
        latest=_latest(writes, partners, parcel_id),
    )


class NotAsked(ReadView):
    parcel_id: UUID


@router.post(
    "/{parcel_id}/return/not-asked",
    response_model=NotAsked,
    dependencies=[requires(Permission.PARCELS_RETURN)],
)
def say_that_nobody_asked(parcel_id: UUID, writes: SignedInWrites, partners: Partners) -> Any:
    """For the seller of a parcel that our staff sent back with `SELLER_ASKED`. Somebody else of
    support looks at it. Refused with `nobody_said_so` when that is not what was written, and with
    `already_said` the second time."""

    def work(uow: UnitOfWork) -> Any:
        seller_did_not_ask(uow, partners).handle(parcel_id)
        return {"parcel_id": parcel_id}

    return writes.run(
        work,
        permit=lambda uow: seller_did_not_ask(uow, partners).permit(parcel_id),
        view=NotAsked,
    )


@router.post(
    "/{parcel_id}/collect-here",
    response_model=ParcelStanding,
    dependencies=[requires(Permission.PARCELS_REDIRECT)],
)
def let_recipient_collect_here(
    parcel_id: UUID, sent: CollectionHere, writes: SignedInWrites, partners: Partners
) -> Any:
    """For support. The parcel is at a shop that is not its destination, for example because nobody
    was at the door. The recipient agreed to collect it there, and gets a new code. Refused with
    `not_at_a_point` when nobody can collect where it is."""
    command = CollectHere(parcel_id, sent.version)
    return writes.run(
        lambda uow: _standing(uow, partners, collect_here(uow, partners).handle(command)),
        permit=lambda uow: collect_here(uow, partners).permit(parcel_id),
        view=ParcelStanding,
        latest=_latest(writes, partners, parcel_id),
    )


@router.post(
    "/{parcel_id}/rider",
    response_model=ParcelStanding,
    dependencies=[requires(Permission.PARCELS_DISPATCH)],
)
def give_to_rider(
    parcel_id: UUID, sent: RiderChoice, writes: SignedInWrites, partners: Partners
) -> Any:
    """Says who fetches or carries the parcel on the next part of its way. Their phone then gets
    the code they have to check there. Refused with `no_leg_to_give` when a rider is already on
    the last part, or none is left."""
    command = GiveToRider(parcel_id, sent.version, sent.rider_id)
    return writes.run(
        lambda uow: _standing(uow, partners, dispatch(uow, partners).handle(command)),
        permit=lambda uow: dispatch(uow, partners).permit(parcel_id),
        view=ParcelStanding,
        latest=_latest(writes, partners, parcel_id),
    )


@router.post(
    "/{parcel_id}/place",
    response_model=PlaceView,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def keep_place(parcel_id: UUID, writes: SignedInWrites, partners: Partners) -> Any:
    """Takes the place at the pickup point or locker again after its reservation ran out.
    Harmless while it is still kept. Refused with `no_capacity` when the place is full."""
    return writes.run(
        lambda uow: secure_place(uow, partners).for_seller(parcel_id),
        permit=lambda uow: secure_place(uow, partners).permit(parcel_id),
        view=PlaceView,
    )
