import hmac
from datetime import datetime, timedelta
from decimal import Decimal
from functools import partial
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.features.payments.domain.bill import MOST_LINES
from app.features.payments.domain.progress import BillState
from app.features.payments.domain.provider import Because
from app.features.payments.wiring import (
    AskForFees,
    PaymentDesk,
    PaymentProvider,
    UnreadableReport,
    asking_for_fees,
    fee_queries,
    hear_prompt,
    hear_transfer,
    prompt_throttle,
)
from app.shared.access import Permission
from app.shared.errors import NotFound, TooLarge, Unavailable, ValidationFailed
from app.shared.http.access import called_by_a_provider, requires
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import Paging, RawBody, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import (
    EventIntake,
    Replay,
    SignedInWrites,
    event_intake_from,
    replays,
)
from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.request_context import Actor
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from easylocker_rules import normalise_phone

router = APIRouter(tags=["fees"])

COUNTRY, KENYAN = "KE", "+254"
LARGEST_REPORT = 64 * 1024
REPORTS = Limit("payments.reports", 6000, timedelta(minutes=1))
STRANGERS = Limit("payments.reports_from_strangers", 60, timedelta(minutes=10))


def current_desk(request: Request) -> PaymentDesk:
    desk: PaymentDesk = request.app.state.payment_desk
    return desk


def current_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


Desk = Annotated[PaymentDesk, Depends(current_desk)]
Limiter = Annotated[RateLimiter, Depends(current_limiter)]


class PayFrom(RequestModel):
    phone: str = Field(
        max_length=30,
        description="The M-Pesa number that pays. The prompt goes there. It need not be the number"
        " of the person who asks.",
    )

    @field_validator("phone")
    @classmethod
    def read_the_phone(cls, value: str) -> str:
        found = normalise_phone(value, COUNTRY)
        if found is None or not found.startswith(KENYAN):
            raise ValueError("give the mobile number that pays")
        return found


class NewBill(PayFrom):
    parcel_ids: list[UUID] = Field(min_length=1, max_length=MOST_LINES)
    expected_total: Decimal = Field(
        max_digits=12,
        decimal_places=2,
        gt=0,
        description="The sum that the page showed. Refused with `total_changed` when it is"
        " another one by now.",
    )

    @field_validator("parcel_ids")
    @classmethod
    def refuse_twice_the_same(cls, value: list[UUID]) -> list[UUID]:
        if len(set(value)) != len(value):
            raise ValueError("a parcel is named twice")
        return value


class ParcelOnBill(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    tracking_number: str
    amount: Decimal


class PayByHand(BaseModel):
    """For M-Pesa, Lipa na M-Pesa, Pay Bill."""

    model_config = ConfigDict(from_attributes=True)

    paybill: str
    account: str = Field(description="What to type as the account number. Only digits.")
    amount: Decimal = Field(description="Exactly this. Another amount goes to a person first.")


class BillItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    seller_id: UUID
    amount: Decimal
    currency: str
    state: BillState = Field(
        description="`asking`: the prompt is about to leave. `on_the_phone`: it is out. `checking`:"
        " nobody knows yet, and we ask M-Pesa. `not_paid`: it ended without money, see `because`."
        " `with_finance`: a person of ours looks at it. While it is one of the first three, say"
        " that nobody should pay a second time."
    )
    because: Because | None = Field(description="Why the last prompt brought nothing.")
    may_ask_again: bool
    by_hand: PayByHand | None = Field(
        description="How to pay without a prompt. Null as long as a prompt may still be answered."
    )
    phone_ends_in: str | None = Field(description="The last two digits of the number asked.")
    asked_at: datetime | None
    paid_at: datetime | None
    created_at: datetime
    parcels: list[ParcelOnBill]


class BillView(BillItem, ReadView):
    pass


class BillPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[BillItem]
    next_cursor: str | None


class DueItem(BaseModel):
    """A parcel that waits for its fee. It does not travel before."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tracking_number: str
    recipient_name: str
    amount: Decimal
    currency: str
    created_at: datetime
    bill: BillItem | None = Field(description="The newest payment that was asked for it.")


class DuePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[DueItem]
    next_cursor: str | None
    count: int = Field(description="All that wait, not only those on this page.")
    total: Decimal


@router.get("/fees/due", response_model=DuePage, dependencies=[requires(Permission.FEES_READ)])
def list_due(reads: SignedInReads, desk: Desk, paging: Paging) -> Any:
    """The seller's parcels that wait for our fee, the oldest first."""
    actor = reads.context.actor
    return reads.run(lambda session: fee_queries(session, desk).due(actor, paging), view=DuePage)


@router.get("/fee-bills", response_model=BillPage, dependencies=[requires(Permission.FEES_READ)])
def list_bills(reads: SignedInReads, desk: Desk, paging: Paging) -> Any:
    actor = reads.context.actor
    return reads.run(lambda session: fee_queries(session, desk).bills(actor, paging), view=BillPage)


@router.get(
    "/fee-bills/{bill_id}", response_model=BillView, dependencies=[requires(Permission.FEES_READ)]
)
def show_bill(bill_id: UUID, reads: SignedInReads, desk: Desk) -> Any:
    """Ask every few seconds while somebody waits for the prompt."""
    actor = reads.context.actor
    return reads.run(lambda session: fee_queries(session, desk).bill(actor, bill_id), view=BillView)


BY_ID = Replay.rebuilt(lambda bill: {"id": str(bill.id)})


def _provider(desk: PaymentDesk) -> PaymentProvider:
    if desk.provider is None:
        raise Unavailable("Nobody can pay at the moment. Try again later.", code="no_provider")
    return desk.provider


def _shown(uow: UnitOfWork, desk: PaymentDesk, bill_id: UUID) -> Any:
    uow.session.flush()
    return fee_queries(uow.session, desk).bill(uow.context.actor, bill_id)


@router.post(
    "/fee-bills",
    status_code=201,
    response_model=BillView,
    dependencies=[requires(Permission.FEES_PAY)],
)
@replays(BY_ID)
def ask_for_fees(body: NewBill, writes: SignedInWrites, desk: Desk, limiter: Limiter) -> Any:
    """Asks for the fee of one parcel or of up to 50 together, with a prompt on a phone.

    `payment_underway` names the bill in `details.bill_id` that already holds one of the parcels:
    show that one. `nothing_due` names the parcels that need no payment now."""
    provider = _provider(desk)
    wanted = AskForFees(tuple(body.parcel_ids), Secret(body.phone), body.expected_total)

    def ask(uow: UnitOfWork) -> Any:
        bill_id = asking_for_fees(uow, provider, desk.carriage_terms).ask(
            wanted, prompt_throttle(limiter)
        )
        return _shown(uow, desk, bill_id)

    return writes.run(
        ask,
        permit=lambda uow: asking_for_fees(uow, provider, desk.carriage_terms).permit(),
        view=BillView,
        status_code=201,
        reload=lambda uow, kept: _shown(uow, desk, UUID(kept["id"])),
    )


@router.post(
    "/fee-bills/{bill_id}/prompts",
    response_model=BillView,
    dependencies=[requires(Permission.FEES_PAY)],
)
@replays(BY_ID)
def ask_again(
    bill_id: UUID, body: PayFrom, writes: SignedInWrites, desk: Desk, limiter: Limiter
) -> Any:
    """Another prompt for a bill that was `not_paid`, to the same phone or to another."""
    provider = _provider(desk)

    def ask(uow: UnitOfWork) -> Any:
        commands = asking_for_fees(uow, provider, desk.carriage_terms)
        commands.ask_again(bill_id, Secret(body.phone), prompt_throttle(limiter))
        return _shown(uow, desk, bill_id)

    return writes.run(
        ask,
        permit=lambda uow: asking_for_fees(uow, provider, desk.carriage_terms).permit(),
        view=BillView,
        reload=lambda uow, kept: _shown(uow, desk, UUID(kept["id"])),
    )


class ReportTaken(BaseModel):
    """In the form that M-Pesa expects. It says that we have it, and nothing about what we know."""

    ResultCode: int = 0
    ResultDesc: str = "Accepted"


def reporting_provider(
    secret: Annotated[str, Path(max_length=128)],
    desk: Desk,
    limiter: Limiter,
    address: CurrentAddress,
) -> Actor:
    """A wrong secret and a wrong address get the same answer. Whoever passes both can only make us
    ask M-Pesa, and never make anything paid."""
    given, expected = secret.encode(), desk.report_secret
    is_right = expected is not None and hmac.compare_digest(given, expected.encode())
    if desk.provider is None or not is_right or not desk.may_report(address):
        count_attempt(limiter, STRANGERS, address.neighbourhood)
        raise NotFound
    count_attempt(limiter, REPORTS, desk.provider.name)
    return Actor.provider(desk.provider.name)


@router.post(
    "/payment-reports/{secret}/{kind}",
    response_model=ReportTaken,
    dependencies=[called_by_a_provider()],
    include_in_schema=False,
)
def take_report(
    kind: Literal["prompt", "transfer"],
    intake: Annotated[EventIntake, Depends(event_intake_from(reporting_provider))],
    desk: Desk,
    body: RawBody,
) -> Any:
    if len(body) > LARGEST_REPORT:
        raise TooLarge
    provider = _provider(desk)
    try:
        if kind == "prompt":
            intake.apply(partial(hear_prompt, event=provider.read_prompt_report(body)))
        else:
            intake.apply(partial(hear_transfer, transfer=provider.read_transfer_report(body)))
    except UnreadableReport:
        raise ValidationFailed("This is not a report we can read.") from None
    return intake.answer({}, view=ReportTaken)
