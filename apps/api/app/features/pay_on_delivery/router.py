from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.features.pay_on_delivery.commands.answering import Answer, Waiver
from app.features.pay_on_delivery.commands.payee import SetPayee
from app.features.pay_on_delivery.commands.settling import Settle
from app.features.pay_on_delivery.domain.payee import PayeeKind
from app.features.pay_on_delivery.domain.record import (
    Channel,
    CodStatus,
    ConfirmedBy,
    Settlement,
    WaiveReason,
)
from app.features.pay_on_delivery.wiring import (
    CounterPartners,
    PayeePartners,
    answering,
    pay_on_delivery_queries,
    payee_commands,
    payment_at_the_counter,
    settling,
    show_payment,
    show_payments,
)
from app.shared.access import Permission
from app.shared.errors import Unauthenticated
from app.shared.http.access import requires, signed_by_a_device
from app.shared.http.actor import PresentedToken
from app.shared.http.dependencies import CurrentKernel, Paging, RawBody, RequestModel
from app.shared.http.looks import COUNTED_PARCEL, CountedNames
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import (
    EventIntake,
    Latest,
    Replay,
    SignedInWrites,
    Writes,
    event_intake_from,
    replays,
)
from app.shared.ports import Subject
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/pay-on-delivery", tags=["pay on delivery"])

Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


def connected_partners(request: Request) -> PayeePartners:
    partners: PayeePartners = request.app.state.payee_partners
    return partners


Partners = Annotated[PayeePartners, Depends(connected_partners)]


class PayeeShown(BaseModel):
    """Where recipients pay the seller. The seller typed it, and nobody has checked it."""

    model_config = ConfigDict(from_attributes=True)

    kind: PayeeKind
    public_number: str | None = Field(
        description="The till. Null for a Pochi number, which is somebody's phone number."
    )
    ends_in: str = Field(description="The last two digits, to tell two apart.")
    registered_name: str | None = Field(
        description="As the seller typed it. Null on a till that was set without one."
    )


class PaymentItem(BaseModel):
    """A recipient pays `payee`, which is the seller's own as it was at booking."""

    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    seller_id: UUID
    version: int
    status: CodStatus
    tracking_number: str
    parcel_status: str
    recipient_name: str
    pickup_deadline: datetime | None
    amount: Decimal
    currency: str
    payee_till: str | None = Field(
        description="The older form of `payee`: null for a Pochi number too."
    )
    payee: PayeeShown | None = Field(
        description="Null on a parcel that was booked before payees were kept."
    )
    created_at: datetime
    claimed_at: datetime | None = Field(
        description="When we heard that the recipient says they paid. It proves nothing."
    )
    recipient_told_at: datetime | None = Field(
        description="When the recipient was told to wait or leave. Their time to collect stands"
        " still from then until the answer."
    )
    with_support_since: datetime | None
    confirmed_at: datetime | None
    confirmed_by_kind: ConfirmedBy | None
    confirmed_by: UUID | None
    disputed_at: datetime | None
    disputed_by: UUID | None
    waived_at: datetime | None
    waived_by: UUID | None
    waive_reason: WaiveReason | None
    waive_note: str | None
    claims: int = Field(description="How often the recipient said that they paid.")
    claim_made_at: datetime | None = Field(
        description="When the recipient said it, by the clock of the phone that wrote it down. It"
        " is earlier than `claimed_at` when that phone was offline. No time is counted from it."
    )
    seller_asked_at: datetime | None = Field(
        description="When a message about this claim was handed to a provider for somebody who can"
        " answer. Null until then: do not say that the seller was asked."
    )
    seller_asked_by: Channel | None
    seller_ask_failed_at: datetime | None = Field(
        description="Nobody at the seller could be told so far. Null again once somebody was."
    )
    wait_ended_at: datetime | None = Field(
        description="When we gave up waiting for the seller. The time to collect goes on since."
    )
    to_settle_since: datetime | None = Field(
        description="The parcel ended without a delivery, and somebody said that it was paid. It"
        " stays in the list until `settled_at`."
    )
    settlement_with_support_since: datetime | None
    repaid_at: datetime | None = Field(
        description="When the seller said that they paid it back. The recipient may not agree."
    )
    repaid_by: UUID | None
    settled_at: datetime | None
    settled_by: UUID | None
    settlement: Settlement | None
    settlement_note: str | None


class PaymentView(PaymentItem, ReadView):
    pass


class PaymentPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[PaymentItem]
    next_cursor: str | None


class PaymentAnswered(ReadView):
    """Kept whole for a repeat, so it has nothing personal in it."""

    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    version: int
    status: CodStatus
    confirmed_at: datetime | None
    disputed_at: datetime | None
    waived_at: datetime | None
    waive_reason: WaiveReason | None
    repaid_at: datetime | None
    settled_at: datetime | None
    settlement: Settlement | None


class AnswerRequest(RequestModel):
    version: Version


class WaiverRequest(RequestModel):
    version: Version
    reason: WaiveReason
    note: Annotated[
        str, Field(max_length=500, description="Needed when the reason is `OTHER`.")
    ] = ""


class SettlementRequest(RequestModel):
    version: Version
    settlement: Settlement
    note: Annotated[str, Field(min_length=1, max_length=500, description="Who told you, and when.")]


class NewTill(RequestModel):
    """version is 0 when there is none yet."""

    version: Annotated[int, Field(ge=0, le=2_147_483_646, strict=True)]
    kind: PayeeKind = PayeeKind.TILL
    till: Annotated[
        str,
        Field(
            min_length=1,
            max_length=20,
            examples=["55 501"],
            description="The till number, or the phone number of the Pochi la Biashara.",
        ),
    ]
    registered_name: Annotated[
        str | None,
        Field(
            max_length=80,
            description="The name M-Pesa shows to who pays. The buyer compares it. Needed for a"
            " Pochi number, and asked for with a till.",
        ),
    ] = None
    is_pochi: bool = Field(
        default=False,
        description="The seller says that this phone number receives payments with Pochi la"
        " Biashara. Nobody can look that up.",
    )


class TillView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    version: int = Field(description="0 while there is no till.")
    till: str | None = Field(
        description="As it was typed. Null for a Pochi number: `payee` says how it ends."
    )
    payee: PayeeShown | None
    pay_on_delivery_available: bool = Field(
        description="Whether your organisation can book with pay on delivery now."
    )
    changed_at: datetime | None


def _own_till(uow: UnitOfWork) -> Any:
    return pay_on_delivery_queries(uow.session).payee(uow.context.actor)


@router.get("/till", response_model=TillView, dependencies=[requires(Permission.PARCELS_BOOK)])
def read_till(reads: SignedInReads) -> Any:
    """Ask this before you offer pay on delivery."""
    actor = reads.context.actor
    return reads.run(lambda session: pay_on_delivery_queries(session).payee(actor), view=TillView)


@router.put(
    "/till", response_model=TillView, dependencies=[requires(Permission.ORGANISATIONS_UPDATE)]
)
@replays(
    Replay.rebuilt(
        keep=lambda till: {"version": till.version}, load=lambda uow, kept: _own_till(uow)
    )
)
def set_till(
    sent: NewTill, writes: SignedInWrites, partners: Partners, token: PresentedToken
) -> Any:
    """Where buyers pay for later bookings. Booked parcels keep the payee they were booked with.
    Refused with `proof_needed` unless you signed in within the last 15 minutes, and with
    `invalid_till`, `invalid_pochi` or `invalid_payee_name` when it does not look like one. A
    phone number is accepted only as a Pochi la Biashara, and only when `is_pochi` says so, else
    `pochi_not_declared`. Every administrator is told."""
    actor = writes.context.actor
    command = SetPayee(sent.kind, sent.till, sent.registered_name, sent.is_pochi, sent.version)

    def change(uow: UnitOfWork) -> Any:
        payee_commands(uow, partners).set(command, token)
        return _own_till(uow)

    return writes.run(
        change,
        permit=lambda uow: payee_commands(uow, partners).permit(),
        view=TillView,
        latest=Latest(
            Subject("seller_till", actor.organisation_id or UUID(int=0)),
            lambda session: pay_on_delivery_queries(session).payee(actor),
        ),
    )


@router.get(
    "",
    response_model=PaymentPage,
    dependencies=[requires(Permission.PARCELS_READ)],
)
def list_payments(
    reads: SignedInReads,
    paging: Paging,
    names: CountedNames,
    status: Annotated[list[CodStatus], Query(max_length=len(CodStatus))] = [],  # noqa: B006
    with_support: bool = False,
    to_settle: Annotated[
        bool | None,
        Query(
            description="True leaves only parcels that ended without a delivery whose payment is"
            " still open. False leaves only parcels on their way."
        ),
    ] = None,
) -> Any:
    """Payments that are not settled, oldest booking first. `status=CLAIMED_PAID` are the ones a
    recipient waits for. `with_support` leaves those that support has taken over."""

    def found(uow: UnitOfWork) -> Any:
        page = show_payments(
            uow, status, names.page(paging), with_support=with_support, to_settle=to_settle
        )
        names.count([item.parcel_id for item in page.items])
        return page

    with names:
        return reads.run_recorded(found, view=PaymentPage)


@router.get(
    "/{parcel_id}",
    response_model=PaymentView,
    dependencies=[requires(Permission.PARCELS_READ), COUNTED_PARCEL],
)
def read_payment(parcel_id: UUID, reads: SignedInReads) -> Any:
    return reads.run_recorded(lambda uow: show_payment(uow, parcel_id), view=PaymentView)


def _stored(uow: UnitOfWork, parcel_id: UUID) -> Any:
    return pay_on_delivery_queries(uow.session).one(uow.context.actor, parcel_id)


def _latest(context: RequestContext, parcel_id: UUID) -> Latest:
    actor = context.actor
    return Latest(
        Subject("pay_on_delivery", parcel_id),
        lambda session: pay_on_delivery_queries(session).one(actor, parcel_id),
    )


def _answer(writes: Writes, parcel_id: UUID, decide: Any) -> Any:
    def work(uow: UnitOfWork) -> Any:
        decide(uow)
        return _stored(uow, parcel_id)

    return writes.run(
        work,
        permit=lambda uow: answering(uow).permit(parcel_id),
        view=PaymentAnswered,
        latest=_latest(writes.context, parcel_id),
    )


@router.post(
    "/{parcel_id}/confirm",
    response_model=PaymentAnswered,
    dependencies=[requires(Permission.PAY_ON_DELIVERY_ANSWER)],
)
def confirm(parcel_id: UUID, sent: AnswerRequest, writes: SignedInWrites) -> Any:
    """You see the money in your till. The parcel can then be handed over, and this cannot be
    taken back."""
    answer = Answer(parcel_id, sent.version)
    return _answer(writes, parcel_id, lambda uow: answering(uow).confirm(answer))


@router.post(
    "/{parcel_id}/dispute",
    response_model=PaymentAnswered,
    dependencies=[requires(Permission.PAY_ON_DELIVERY_ANSWER)],
)
def dispute(parcel_id: UUID, sent: AnswerRequest, writes: SignedInWrites) -> Any:
    """The recipient says they paid, and you did not receive it. The parcel stays where it is.
    You can still confirm it when the money comes, or waive it."""
    answer = Answer(parcel_id, sent.version)
    return _answer(writes, parcel_id, lambda uow: answering(uow).dispute(answer))


@router.post(
    "/{parcel_id}/waive",
    response_model=PaymentAnswered,
    dependencies=[requires(Permission.PAY_ON_DELIVERY_ANSWER)],
)
def waive(parcel_id: UUID, sent: WaiverRequest, writes: SignedInWrites) -> Any:
    """You let the parcel go without this payment. This cannot be taken back."""
    waiver = Waiver(parcel_id, sent.version, sent.reason, sent.note)
    return _answer(writes, parcel_id, lambda uow: answering(uow).waive(waiver))


@router.post(
    "/{parcel_id}/repaid",
    response_model=PaymentAnswered,
    dependencies=[requires(Permission.PAY_ON_DELIVERY_ANSWER)],
)
def say_repaid(parcel_id: UUID, sent: AnswerRequest, writes: SignedInWrites) -> Any:
    """You sent the recipient their money back, from your own till or phone. We ask them. Refused
    with `nothing_to_settle` unless the parcel ended without a delivery."""
    answer = Answer(parcel_id, sent.version)
    return _answer(writes, parcel_id, lambda uow: answering(uow).say_repaid(answer))


@router.post(
    "/{parcel_id}/settle",
    response_model=PaymentAnswered,
    dependencies=[requires(Permission.PAY_ON_DELIVERY_SETTLE)],
)
def settle(parcel_id: UUID, sent: SettlementRequest, writes: SignedInWrites) -> Any:
    """For support, after asking both sides how the money of a parcel that ended without a
    delivery was settled. It leaves the list, and this cannot be taken back."""
    command = Settle(parcel_id, sent.version, sent.settlement, sent.note)

    def work(uow: UnitOfWork) -> Any:
        settling(uow, writes.is_own).settle(command)
        return _stored(uow, parcel_id)

    return writes.run(
        work,
        permit=lambda uow: settling(uow, writes.is_own).permit(),
        view=PaymentAnswered,
        latest=_latest(writes.context, parcel_id),
    )


class PaymentAsked(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: UUID
    parcel_id: UUID


class PayeeInFull(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: PayeeKind
    number: str = Field(description="Show it to who pays. Do not keep it on the device.")
    registered_name: str | None = Field(
        description="Ask the buyer to compare it with the name M-Pesa shows. Nobody checked it."
    )


class PaymentHere(ReadView):
    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    status: CodStatus
    amount: Decimal
    currency: str
    payee: PayeeInFull | None = Field(
        description="Null once somebody said that it was paid, so that nobody pays twice, and on"
        " a parcel that was booked before payees were kept."
    )
    said_paid_at: datetime | None = Field(
        description="When the buyer said that they paid, at the counter or on their own page. Set"
        " while the seller has not answered."
    )
    sealed_goods: str | None = Field(
        description="Null: let the buyer look inside before they pay. Else say why they cannot, and"
        " that they may refuse it unopened."
    )


def current_counters(request: Request) -> CounterPartners:
    partners: CounterPartners = request.app.state.counter_partners
    return partners


Counters = Annotated[CounterPartners, Depends(current_counters)]


def paying_device(
    kernel: CurrentKernel,
    body: RawBody,
    partners: Counters,
    device_signature: Annotated[
        str | None,
        Header(
            description="Over 'easylocker/device-request/v1', a new line, 'pay-to', a new line "
            "and the body as it is sent, with the device's key, in lower-case hexadecimal."
        ),
    ] = None,
) -> Actor:
    """An unknown device, a wrong signature and an unreadable request get the same answer."""
    signature = device_signature
    try:
        asked = PaymentAsked.model_validate_json(body)
    except ValidationError:
        asked = None
    if asked is not None and signature is not None:
        sender = kernel.read(lambda db: partners.sender(db, asked.device_id, body, signature))
        if sender is not None:
            return sender
    raise Unauthenticated("This request is not signed by a known device.")


@router.post(
    "/pay-to",
    response_model=PaymentHere,
    dependencies=[signed_by_a_device()],
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": PaymentAsked.model_json_schema()}},
        }
    },
)
def show_where_to_pay(
    intake: Annotated[EventIntake, Depends(event_intake_from(paying_device))],
    body: RawBody,
    partners: Counters,
) -> Any:
    """What a phone at a counter or a door shows a buyer who has to pay: how much, to whom, and
    under which name. Only for the parcel's holder, while it waits for its recipient. It changes
    nothing and needs the network, as the seller's answer does."""
    asked = PaymentAsked.model_validate_json(body)
    found = intake.apply(
        lambda uow: payment_at_the_counter(uow.session, partners, asked.device_id, asked.parcel_id)
    )
    return intake.answer(found, view=PaymentHere)
