from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.pay_on_delivery.commands.answering import Answer, Waiver
from app.features.pay_on_delivery.commands.settling import Settle
from app.features.pay_on_delivery.commands.till import SetTill
from app.features.pay_on_delivery.domain.record import (
    Channel,
    CodStatus,
    ConfirmedBy,
    Settlement,
    WaiveReason,
)
from app.features.pay_on_delivery.wiring import (
    TillPartners,
    answering,
    pay_on_delivery_queries,
    settling,
    show_payment,
    show_payments,
    till_commands,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.actor import PresentedToken
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.request_context import RequestContext
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/pay-on-delivery", tags=["pay on delivery"])

Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


def connected_partners(request: Request) -> TillPartners:
    partners: TillPartners = request.app.state.till_partners
    return partners


Partners = Annotated[TillPartners, Depends(connected_partners)]


class PaymentItem(BaseModel):
    """A recipient pays `payee_till`, which is the seller's own till as it was at booking. Nobody
    has checked whose till it is."""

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
        description="None on a parcel that was booked before tills were kept."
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
    till: Annotated[str, Field(min_length=1, max_length=20, examples=["55 501"])]


class TillView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    version: int = Field(description="0 while there is no till.")
    till: str | None = Field(description="As it was typed. Nobody has checked whose it is.")
    pay_on_delivery_available: bool = Field(
        description="Whether your organisation can book with pay on delivery now."
    )
    changed_at: datetime | None


def _own_till(uow: UnitOfWork) -> Any:
    return pay_on_delivery_queries(uow.session).till(uow.context.actor)


@router.get("/till", response_model=TillView, dependencies=[requires(Permission.PARCELS_BOOK)])
def read_till(reads: SignedInReads) -> Any:
    """Ask this before you offer pay on delivery."""
    actor = reads.context.actor
    return reads.run(lambda session: pay_on_delivery_queries(session).till(actor), view=TillView)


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
    """Where buyers pay for later bookings. Booked parcels keep the till they were booked with.
    Refused with `proof_needed` unless you signed in within the last 15 minutes, and with
    `invalid_till` when it does not look like a till number. Every administrator is told."""
    actor = writes.context.actor
    command = SetTill(sent.till, sent.version)

    def change(uow: UnitOfWork) -> Any:
        till_commands(uow, partners).set(command, token)
        return _own_till(uow)

    return writes.run(
        change,
        permit=lambda uow: till_commands(uow, partners).permit(),
        view=TillView,
        latest=Latest(
            Subject("seller_till", actor.organisation_id or UUID(int=0)),
            lambda session: pay_on_delivery_queries(session).till(actor),
        ),
    )


@router.get("", response_model=PaymentPage, dependencies=[requires(Permission.PARCELS_READ)])
def list_payments(
    reads: SignedInReads,
    paging: Paging,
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
    return reads.run_recorded(
        lambda uow: show_payments(
            uow, status, paging, with_support=with_support, to_settle=to_settle
        ),
        view=PaymentPage,
    )


@router.get(
    "/{parcel_id}", response_model=PaymentView, dependencies=[requires(Permission.PARCELS_READ)]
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
        settling(uow).settle(command)
        return _stored(uow, parcel_id)

    return writes.run(
        work,
        permit=lambda uow: settling(uow).permit(),
        view=PaymentAnswered,
        latest=_latest(writes.context, parcel_id),
    )
