import hmac
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import partial
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.features.payments.domain.bill import MOST_LINES
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.matching import Difference, Finding
from app.features.payments.domain.money import Money
from app.features.payments.domain.payout import PayoutOrder
from app.features.payments.domain.portal import MOST_CHARACTERS, PortalKind
from app.features.payments.domain.progress import BillState
from app.features.payments.domain.provider import Because
from app.features.payments.domain.refund import (
    RefundOrder,
    RefundReason,
    RefundStanding,
    RefundWay,
)
from app.features.payments.domain.terms import PaymentMethod
from app.features.payments.queries import NextStep, RefundStep
from app.features.payments.queries.receipts import Whereabouts
from app.features.payments.queries.statements import LineKind
from app.features.payments.wiring import (
    AskForFees,
    GiveBackForParcel,
    PaymentDesk,
    PaymentProvider,
    PayoutDesk,
    PortalFile,
    RefundDesk,
    Returned,
    SentByHand,
    SetPayoutNumber,
    UnreadableReport,
    asking_for_fees,
    fee_queries,
    finance_desk,
    finance_queries,
    hear_payout,
    hear_prompt,
    hear_refund,
    hear_transfer,
    match_desk,
    match_queries,
    own_payout_number,
    payout_desk,
    payout_number_commands,
    payout_queries,
    portal_queries,
    prompt_throttle,
    reading_portal,
    receipt_queries,
    refund_desk,
    show_nobodys_money,
    show_payee,
    show_payer,
    statement_queries,
    write_ledger,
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
from app.shared.standing import NamesOf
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


SELLER_OF = Query(description="For our staff, who say whose. A seller always gets their own.")
PORTAL_FILES = "/finance/portal-statements"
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


class GivenBackItem(BaseModel):
    """Money that goes back to the number that paid."""

    model_config = ConfigDict(from_attributes=True)

    amount: Decimal
    at: datetime | None = Field(description="Null as long as it is on its way.")
    receipt: str | None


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
    given_back: list[GivenBackItem]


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
def list_due(
    reads: SignedInReads,
    desk: Desk,
    paging: Paging,
    seller_id: Annotated[UUID | None, SELLER_OF] = None,
) -> Any:
    """The seller's parcels that wait for our fee, the oldest first."""
    actor = reads.context.actor
    return reads.run(
        lambda session: fee_queries(session, desk).due(actor, paging, seller_id), view=DuePage
    )


@router.get("/fee-bills", response_model=BillPage, dependencies=[requires(Permission.FEES_READ)])
def list_bills(
    reads: SignedInReads,
    desk: Desk,
    paging: Paging,
    seller_id: Annotated[UUID | None, SELLER_OF] = None,
) -> Any:
    """The newest first."""
    actor = reads.context.actor
    return reads.run(
        lambda session: fee_queries(session, desk).bills(actor, paging, seller_id), view=BillPage
    )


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
    kind: Literal["prompt", "transfer", "refund", "payout"],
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
        elif kind == "refund":
            event = provider.read_refund_report(body)
            intake.apply(partial(hear_refund, event=event, claims=desk.claims))
        elif kind == "payout":
            event = provider.read_payout_report(body)
            intake.apply(partial(hear_payout, event=event, claims=desk.claims))
        else:
            intake.apply(partial(hear_transfer, transfer=provider.read_transfer_report(body)))
    except UnreadableReport:
        raise ValidationFailed("This is not a report we can read.") from None
    return intake.answer({}, view=ReportTaken)


class StatementPart(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    label: str
    amount: Decimal


class StatementView(ReadView):
    """This is no invoice and no receipt for tax. Say so on the page."""

    model_config = ConfigDict(from_attributes=True)

    seller_id: UUID
    month: str
    begins_on: date
    ends_before: date
    is_closed: bool = Field(
        description="The month is over and its last day was compared with M-Pesa's list. Before"
        " that, lines can still be added."
    )
    currency: str
    paid: Decimal
    not_used: Decimal = Field(description="It came and paid nothing: twice, or another amount.")
    given_back: Decimal
    remains: Decimal = Field(description="Paid and not used, less given back. Can be below zero.")
    parts: list[StatementPart] = Field(
        description="What the paid prices are made of. It does not say whose money a part is."
    )


class StatementItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime = Field(description="When the money came or went.")
    kind: LineKind
    amount: Decimal
    receipt: str | None
    parcel_id: UUID | None
    tracking_number: str | None
    parts: list[StatementPart]


class StatementLines(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[StatementItem]
    next_cursor: str | None


def month_asked(
    month: Annotated[str, Path(pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$", description="As 2026-12.")],
) -> date:
    return date.fromisoformat(f"{month}-01")


Month = Annotated[date, Depends(month_asked)]


@router.get(
    "/fee-statements/{month}",
    response_model=StatementView,
    dependencies=[requires(Permission.FEES_READ)],
)
def show_statement(
    month: Month, reads: SignedInReads, seller_id: Annotated[UUID | None, SELLER_OF] = None
) -> Any:
    """What a seller paid us in a month and what went back, by the days of Nairobi."""
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: statement_queries(session).one(actor, month, seller_id, now, "KES"),
        view=StatementView,
    )


@router.get(
    "/fee-statements/{month}/lines",
    response_model=StatementLines,
    dependencies=[requires(Permission.FEES_READ)],
)
def list_statement_lines(
    month: Month,
    reads: SignedInReads,
    paging: Paging,
    seller_id: Annotated[UUID | None, SELLER_OF] = None,
) -> Any:
    """The oldest first."""
    actor = reads.context.actor
    return reads.run(
        lambda session: statement_queries(session).lines(actor, month, seller_id, paging),
        view=StatementLines,
    )


class PayoutNumberItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    phone_ends_in: str
    registered_name: str
    set_at: datetime
    set_by_name: str | None
    usable_from: datetime = Field(description="Nothing is paid on it before.")
    ended_at: datetime | None


class PayoutNumberView(ReadView):
    """The whole number is never read back."""

    model_config = ConfigDict(from_attributes=True)

    version: int = Field(description="0 while there is none.")
    current: PayoutNumberItem | None
    before: list[PayoutNumberItem] = Field(description="The newest first.")


class NewPayoutNumber(PayFrom):
    phone: str = Field(max_length=30, description="A Kenyan number that is registered for M-Pesa.")
    registered_name: str = Field(
        max_length=80, description="As M-Pesa shows it. We compare it before we send by hand."
    )
    version: int = Field(ge=0)


def _own_number(uow: UnitOfWork, names_of: NamesOf) -> Any:
    return own_payout_number(uow.session, uow.context.actor, names_of, uow.context.now())


@router.get(
    "/payout-number",
    response_model=PayoutNumberView,
    dependencies=[requires(Permission.SELLER_MONEY_READ)],
)
def read_payout_number(reads: SignedInReads) -> Any:
    """Where we pay the seller what a claim decided, and every number before it."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: own_payout_number(session, actor, reads.names_of, now),
        view=PayoutNumberView,
    )


@router.put(
    "/payout-number",
    response_model=PayoutNumberView,
    dependencies=[requires(Permission.ORGANISATIONS_UPDATE)],
)
@replays(Replay.rebuilt(lambda number: {"version": number.version}))
def set_payout_number(body: NewPayoutNumber, writes: SignedInWrites, desk: Desk) -> Any:
    """`proof_needed`: sign in again first. Every administrator hears of it. A new number waits
    until `usable_from`, and a claim that was opened before it takes a second person of ours."""
    wanted = SetPayoutNumber(body.phone, body.registered_name, body.version)

    def change(uow: UnitOfWork) -> Any:
        payout_number_commands(uow, desk).set(wanted)
        return _own_number(uow, writes.names_of)

    return writes.run(
        change,
        permit=lambda uow: payout_number_commands(uow, desk).permit(),
        view=PayoutNumberView,
        reload=lambda uow, kept: _own_number(uow, writes.names_of),
    )


finance_router = APIRouter(prefix="/finance", tags=["finance"])


class CaseItem(BaseModel):
    """`asked` is what the bill came to and `came` what M-Pesa says that arrived."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reason: FinanceCaseReason
    due_at: datetime
    is_late: bool
    created_at: datetime
    closed_at: datetime | None
    payment_id: UUID
    bill_id: UUID | None
    claim_id: UUID | None = Field(description="When it is a payout for a claim.")
    seller_id: UUID
    asked: Decimal
    came: Decimal | None
    currency: str
    method: PaymentMethod
    receipt: str | None
    steps: list[NextStep]


class CasePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[CaseItem]
    next_cursor: str | None


class MeantParcel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    tracking_number: str
    bill_id: UUID | None


class ReceivedItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    receipt: str
    amount: Decimal
    currency: str
    typed_account: str = Field(description="As the payer typed it. It can be a phone or a name.")
    happened_at: datetime | None
    is_listed: bool = Field(
        description="False while only a callback says so, which anybody could have made up."
    )
    created_at: datetime
    meant: MeantParcel | None = Field(description="The payer typed the number of this parcel.")


class ReceivedPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[ReceivedItem]
    next_cursor: str | None


class FinanceSummaryView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    open_cases: int
    late_cases: int
    nobodys_count: int
    nobodys_total: Decimal
    open_refunds: int
    late_refunds: int
    list_known_until: datetime | None = Field(
        description="How far we read M-Pesa's own list. When it stands still, money can have come"
        " that nobody knows of."
    )
    list_has_a_gap: bool = Field(
        description="Some of the list was never read. Compare with the statement in the portal."
    )


@finance_router.get(
    "/summary",
    response_model=FinanceSummaryView,
    dependencies=[requires(Permission.PAYMENTS_READ)],
)
def show_summary(reads: SignedInReads) -> Any:
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: finance_queries(session, now).summary(actor), view=FinanceSummaryView
    )


@finance_router.get(
    "/cases", response_model=CasePage, dependencies=[requires(Permission.PAYMENTS_READ)]
)
def list_cases(reads: SignedInReads, paging: Paging, is_open: bool = True) -> Any:
    """Payments that a person has to settle, the oldest first."""
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: finance_queries(session, now).cases(actor, paging, is_open=is_open),
        view=CasePage,
    )


@finance_router.get(
    "/received", response_model=ReceivedPage, dependencies=[requires(Permission.PAYMENTS_READ)]
)
def list_nobodys_money(reads: SignedInReads, paging: Paging) -> Any:
    """Money that came in and names no bill. Reading it leaves a record."""
    return reads.run_recorded(lambda uow: show_nobodys_money(uow, paging), view=ReceivedPage)


class AssignMoney(RequestModel):
    bill_id: UUID


class Settled(BaseModel):
    """Load the list again for how things stand."""

    id: UUID


@finance_router.post(
    "/received/{received_id}/assign",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def assign_money(received_id: UUID, body: AssignMoney, writes: SignedInWrites) -> Any:
    """The payer meant that bill and typed something else. Only money that M-Pesa's own list has,
    and only exactly what the bill comes to."""

    def assign(uow: UnitOfWork) -> Any:
        finance_desk(uow, writes.is_own).assign(received_id, body.bill_id)
        return {"id": received_id}

    return writes.run(
        assign, permit=lambda uow: finance_desk(uow, writes.is_own).permit(), view=Settled
    )


@finance_router.post(
    "/cases/{case_id}/ask-again",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def ask_provider_again(case_id: UUID, writes: SignedInWrites) -> Any:
    """Another round of questions to M-Pesa about a payment that stayed unknown."""

    def ask(uow: UnitOfWork) -> Any:
        finance_desk(uow, writes.is_own).ask_again(case_id)
        return {"id": case_id}

    return writes.run(
        ask, permit=lambda uow: finance_desk(uow, writes.is_own).permit(), view=Settled
    )


@finance_router.post(
    "/cases/{case_id}/accept",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def accept_late_money(case_id: UUID, writes: SignedInWrites) -> Any:
    """Money that came after we had given up pays the bill, when it is exactly right."""

    def accept(uow: UnitOfWork) -> Any:
        finance_desk(uow, writes.is_own).accept(case_id)
        return {"id": case_id}

    return writes.run(
        accept, permit=lambda uow: finance_desk(uow, writes.is_own).permit(), view=Settled
    )


class GivenBeforeItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    count: int
    total: Decimal


class RefundItem(BaseModel):
    """`by_hand`: a person returns it in M-Pesa's own portal, by the receipt in `paid_receipt`, and
    then records the receipt of that. `provider`: M-Pesa was asked for it and answers by itself."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reason: RefundReason
    way: RefundWay
    standing: RefundStanding
    amount: Decimal
    currency: str
    created_at: datetime
    due_at: datetime
    is_late: bool
    ended_at: datetime | None
    asked_by_id: UUID | None = Field(description="Null when the system asked.")
    asked_by_name: str | None
    decided_by_id: UUID | None
    decided_by_name: str | None
    seller_id: UUID | None
    bill_id: UUID | None
    parcel_id: UUID | None
    tracking_number: str | None
    paid_amount: Decimal = Field(description="The whole payment, which can be more than `amount`.")
    paid_receipt: str | None
    receipt: str | None
    steps: list[RefundStep]
    given_before: GivenBeforeItem | None = Field(
        description="What the one who asks gave back to this seller in the 30 days before. Show it"
        " to whoever agrees."
    )


class RefundPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[RefundItem]
    next_cursor: str | None


class PayerView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    refund_id: UUID
    phone: str | None = Field(
        description="The number that paid. Null for a payment by hand: M-Pesa tells us only a part"
        " of it, so that one can only be reversed."
    )


class RefundAsked(BaseModel):
    """Load the list again for how it stands."""

    id: UUID
    standing: RefundStanding


@finance_router.get(
    "/refunds", response_model=RefundPage, dependencies=[requires(Permission.PAYMENTS_READ)]
)
def list_refunds(reads: SignedInReads, paging: Paging, is_open: bool = True) -> Any:
    """Money that goes back, the oldest first. Closed ones have the newest first."""
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: finance_queries(session, now).refunds(
            actor, paging, reads.names_of, is_open=is_open
        ),
        view=RefundPage,
    )


@finance_router.get(
    "/refunds/{refund_id}/payer",
    response_model=PayerView,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def show_the_payer(refund_id: UUID, reads: SignedInReads) -> Any:
    """For a refund that cannot be a reversal. It goes to this number and to no other. Reading it
    leaves a record."""
    return reads.run_recorded(lambda uow: show_payer(uow, refund_id), view=PayerView)


def _asks(writes: SignedInWrites, desk: PaymentDesk, ask: Callable[[RefundDesk], Any]) -> Any:
    def run(uow: UnitOfWork) -> Any:
        order = ask(refund_desk(uow, desk, writes.is_own))
        return {"id": order.id, "standing": order.standing}

    return writes.run(
        run,
        permit=lambda uow: refund_desk(uow, desk, writes.is_own).permit(),
        view=RefundAsked,
        status_code=201,
    )


def _does(
    writes: SignedInWrites, desk: PaymentDesk, refund_id: UUID, do: Callable[[RefundDesk], None]
) -> Any:
    def run(uow: UnitOfWork) -> Any:
        do(refund_desk(uow, desk, writes.is_own))
        return {"id": refund_id}

    return writes.run(
        run, permit=lambda uow: refund_desk(uow, desk, writes.is_own).permit(), view=Settled
    )


@finance_router.post(
    "/cases/{case_id}/give-back",
    status_code=201,
    response_model=RefundAsked,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def give_back_for_case(case_id: UUID, writes: SignedInWrites, desk: Desk) -> Any:
    """All of a payment that is of no use: it came twice, too late, or as another amount."""
    return _asks(writes, desk, lambda refunds: refunds.for_case(case_id))


@finance_router.post(
    "/received/{received_id}/give-back",
    status_code=201,
    response_model=RefundAsked,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def give_back_received(received_id: UUID, writes: SignedInWrites, desk: Desk) -> Any:
    """Money that fits no bill. Only once M-Pesa's own list has it."""
    return _asks(writes, desk, lambda refunds: refunds.for_received(received_id))


class GiveBack(RequestModel):
    amount: Decimal = Field(max_digits=12, decimal_places=2, gt=0)
    currency: str = Field(default="KES", pattern=r"^[A-Z]{3}$")


@finance_router.post(
    "/parcels/{parcel_id}/give-back",
    status_code=201,
    response_model=RefundAsked,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def give_back_for_parcel(
    parcel_id: UUID, body: GiveBack, writes: SignedInWrites, desk: Desk
) -> Any:
    """Our service failed after the parcel had left. All or a part of what was paid for it.
    `cancel_it_first`: it has not left, and cancelling returns the money by itself."""
    wanted = GiveBackForParcel(parcel_id, Money(body.amount, body.currency))
    return _asks(writes, desk, lambda refunds: refunds.for_parcel(wanted))


@finance_router.post(
    "/refunds/{refund_id}/approve",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def approve_refund(refund_id: UUID, writes: SignedInWrites, desk: Desk) -> Any:
    """By somebody else than the one who asked."""
    return _does(writes, desk, refund_id, lambda refunds: refunds.approve(refund_id))


@finance_router.post(
    "/refunds/{refund_id}/decline",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def decline_refund(refund_id: UUID, writes: SignedInWrites, desk: Desk) -> Any:
    return _does(writes, desk, refund_id, lambda refunds: refunds.decline(refund_id))


class RecordReturn(RequestModel):
    receipt: str = Field(
        pattern=r"^[A-Z0-9]{8,14}$",
        description="The receipt that M-Pesa made for the return, not the one of the payment.",
    )


@finance_router.post(
    "/refunds/{refund_id}/returned",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def record_return(refund_id: UUID, body: RecordReturn, writes: SignedInWrites, desk: Desk) -> Any:
    """Somebody returned it in M-Pesa's portal."""
    done = Returned(refund_id, body.receipt)
    return _does(writes, desk, refund_id, lambda refunds: refunds.returned(done))


class MatchedDayItem(BaseModel):
    """`lines` and `payments` can differ by those around midnight. Look at the differences."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    day: date
    is_whole: bool = Field(
        description="False when some of M-Pesa's list was never read for that day. Compare it with"
        " the portal by hand."
    )
    lines: int
    lines_total: Decimal
    payments: int
    payments_total: Decimal
    refunds: int
    refunds_total: Decimal
    differences: int
    open_differences: int
    created_at: datetime


class MatchedDays(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[MatchedDayItem]
    next_cursor: str | None


class KindOfDifference(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: Difference
    open: int
    late: int
    wrong: int = Field(description="Somebody looked, and it is not right. It stays open.")


class DifferenceSummary(ReadView):
    kinds: list[KindOfDifference] = Field(description="In the order in which to look.")


class DifferenceItem(BaseModel):
    """`refund_by_hand` and `payout_by_hand`: somebody wrote down that money left, and somebody
    else has to see it in the portal. `only_ours`: we counted money that M-Pesa's list does not
    have. `other_amount`: both
    have it and differ. `only_theirs`: nobody knows whose it is; settle it at `received_id`."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: Difference
    day: date
    ours: Decimal | None
    theirs: Decimal | None
    currency: str
    created_at: datetime
    due_at: datetime
    is_late: bool
    seller_id: UUID | None
    bill_id: UUID | None
    payment_id: UUID | None
    received_id: UUID | None
    refund_id: UUID | None
    payout_id: UUID | None
    portal_line_id: UUID | None
    portal_kind: PortalKind | None
    about_receipt: str | None = Field(
        description="The payment that a reversal in the portal took back. `bill_id` is its bill."
    )
    in_portal: bool | None = Field(
        description="Of money that somebody wrote down as sent: whether a file of the portal has"
        " it. False is serious. Null when no file was read for that day."
    )
    receipt: str | None = Field(description="What to look for in the portal.")
    recorded_by_id: UUID | None = Field(description="This person cannot look at it themselves.")
    recorded_by_name: str | None
    finding: Finding | None
    found_by_name: str | None
    found_at: datetime | None
    closed_at: datetime | None


class DifferencePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[DifferenceItem]
    next_cursor: str | None


@finance_router.get(
    "/matches", response_model=MatchedDays, dependencies=[requires(Permission.PAYMENTS_READ)]
)
def list_matched_days(reads: SignedInReads, paging: Paging) -> Any:
    """Each day of M-Pesa's list against our records, the newest first."""
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: match_queries(session, reads.names_of, now).days(actor, paging),
        view=MatchedDays,
    )


@finance_router.get(
    "/differences/summary",
    response_model=DifferenceSummary,
    dependencies=[requires(Permission.PAYMENTS_READ)],
)
def count_differences(reads: SignedInReads) -> Any:
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: {"kinds": match_queries(session, reads.names_of, now).summary(actor)},
        view=DifferenceSummary,
    )


@finance_router.get(
    "/differences",
    response_model=DifferencePage,
    dependencies=[requires(Permission.PAYMENTS_READ)],
)
def list_differences(
    reads: SignedInReads, paging: Paging, kind: Difference | None = None, is_open: bool = True
) -> Any:
    """The oldest first. Load `refund_by_hand` before the others."""
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: match_queries(session, reads.names_of, now).differences(
            actor, paging, kind, is_open=is_open
        ),
        view=DifferencePage,
    )


class Looked(RequestModel):
    finding: Finding = Field(
        description="`explained`: it is right, and closed. `wrong`: it is not, and stays open until"
        " somebody can say `explained`."
    )


@finance_router.post(
    "/differences/{difference_id}/finding",
    response_model=Settled,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
def record_finding(difference_id: UUID, body: Looked, writes: SignedInWrites) -> Any:
    """Somebody looked in M-Pesa's portal."""

    def look(uow: UnitOfWork) -> Any:
        match_desk(uow, writes.is_own).look(difference_id, body.finding)
        return {"id": difference_id}

    return writes.run(
        look, permit=lambda uow: match_desk(uow, writes.is_own).permit(), view=Settled
    )


class PayoutItem(BaseModel):
    """What a claim decided for the goods. `waits_for_second`: the seller's number is newer than the
    claim. Call an administrator of theirs on a number that was known before."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    claim_id: UUID
    parcel_id: UUID
    tracking_number: str | None
    seller_id: UUID
    amount: Decimal
    currency: str
    way: RefundWay
    standing: RefundStanding
    number_is_newer_than_claim: bool
    phone_ends_in: str
    asked_by_id: UUID | None
    asked_by_name: str | None
    decided_by_id: UUID | None
    decided_by_name: str | None
    receipt: str | None
    created_at: datetime
    ended_at: datetime | None
    steps: list[RefundStep]


class PayoutPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[PayoutItem]
    next_cursor: str | None


class PayeeView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    payout_id: UUID
    phone: str
    registered_name: str = Field(
        description="Compare it with what M-Pesa shows before you send. Stop when it differs."
    )


class PayClaim(RequestModel):
    part: Literal["goods", "price"] = Field(
        description="`goods` goes to the seller's payout number. `price` is what the seller paid us"
        " and goes back to the number that paid."
    )


@finance_router.get(
    "/payouts", response_model=PayoutPage, dependencies=[requires(Permission.PAYMENTS_READ)]
)
def list_payouts(reads: SignedInReads, paging: Paging, is_open: bool = True) -> Any:
    now, actor = reads.context.now(), reads.context.actor
    return reads.run(
        lambda session: payout_queries(session, reads.names_of).page(
            actor, paging, now, is_open=is_open
        ),
        view=PayoutPage,
    )


@finance_router.get(
    "/payouts/{payout_id}/payee",
    response_model=PayeeView,
    dependencies=[requires(Permission.PAYOUTS_SEND)],
)
def show_the_payee(payout_id: UUID, reads: SignedInReads) -> Any:
    """The seller's whole number, to send it by hand. Reading it leaves a record."""
    return reads.run_recorded(
        lambda uow: show_payee(uow, payout_id, reads.names_of), view=PayeeView
    )


@finance_router.post(
    "/claims/{claim_id}/payouts",
    status_code=201,
    response_model=RefundAsked,
    dependencies=[requires(Permission.PAYOUTS_SEND)],
)
def pay_claim(claim_id: UUID, body: PayClaim, writes: SignedInWrites, desk: Desk) -> Any:
    """Pays one part of a decided claim. Not by anybody who prepared or decided it, and only right
    after signing in. A `price` is then in the list of refunds."""

    def ask(uow: UnitOfWork) -> Any:
        order: RefundOrder | PayoutOrder
        if body.part == "goods":
            order = payout_desk(uow, desk, writes.is_own).ask(claim_id)
        else:
            order = refund_desk(uow, desk, writes.is_own).for_claim(claim_id)
        return {"id": order.id, "standing": order.standing}

    return writes.run(
        ask,
        permit=lambda uow: payout_desk(uow, desk, writes.is_own).permit(),
        view=RefundAsked,
        status_code=201,
    )


def _pays(
    writes: SignedInWrites, desk: PaymentDesk, payout_id: UUID, do: Callable[[PayoutDesk], None]
) -> Any:
    def run(uow: UnitOfWork) -> Any:
        do(payout_desk(uow, desk, writes.is_own))
        return {"id": payout_id}

    return writes.run(
        run, permit=lambda uow: payout_desk(uow, desk, writes.is_own).permit(), view=Settled
    )


@finance_router.post(
    "/payouts/{payout_id}/approve",
    response_model=Settled,
    dependencies=[requires(Permission.PAYOUTS_SEND)],
)
def approve_payout(payout_id: UUID, writes: SignedInWrites, desk: Desk) -> Any:
    """You called the seller on a number that was known before, and the new one is theirs."""
    return _pays(writes, desk, payout_id, lambda payouts: payouts.approve(payout_id))


@finance_router.post(
    "/payouts/{payout_id}/decline",
    response_model=Settled,
    dependencies=[requires(Permission.PAYOUTS_SEND)],
)
def decline_payout(payout_id: UUID, writes: SignedInWrites, desk: Desk) -> Any:
    """The claim can then be paid anew."""
    return _pays(writes, desk, payout_id, lambda payouts: payouts.decline(payout_id))


@finance_router.post(
    "/payouts/{payout_id}/sent",
    response_model=Settled,
    dependencies=[requires(Permission.PAYOUTS_SEND)],
)
def record_payout(payout_id: UUID, body: RecordReturn, writes: SignedInWrites, desk: Desk) -> Any:
    """Somebody sent it in M-Pesa's portal."""
    done = SentByHand(payout_id, body.receipt)
    return _pays(writes, desk, payout_id, lambda payouts: payouts.sent(done))


class ReceiptItem(BaseModel):
    """`where` says what `id` is: a payment, received money, a refund, a payout, or a line of a
    portal file, which also names receipts that it is about."""

    model_config = ConfigDict(from_attributes=True)

    where: Whereabouts
    id: UUID
    receipt: str
    amount: Decimal
    currency: str
    at: datetime
    status: str | None
    seller_id: UUID | None
    bill_id: UUID | None


class ReceiptView(ReadView):
    items: list[ReceiptItem] = Field(description="Empty when nobody here knows this receipt.")


Receipt = Annotated[
    str, Query(pattern=r"^[A-Za-z0-9]{8,14}$", description="All of it. Small letters are fine.")
]


@finance_router.get(
    "/receipts", response_model=ReceiptView, dependencies=[requires(Permission.PAYMENTS_READ)]
)
def find_receipt(receipt: Receipt, reads: SignedInReads) -> Any:
    """Everything that is known here under one M-Pesa receipt."""
    actor = reads.context.actor
    return reads.run(
        lambda session: {"items": receipt_queries(session).find(actor, receipt.upper())},
        view=ReceiptView,
    )


@finance_router.get(
    "/ledger/{month}",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "A CSV file."}},
    dependencies=[requires(Permission.PAYMENTS_READ)],
)
def take_ledger(month: Month, reads: SignedInReads, desk: Desk) -> Response:
    """Every movement of a month for the accountant, without phone numbers. It leaves a record. It
    is no invoice and does not say whose money a part is."""
    return reads.run_file(
        lambda uow: write_ledger(uow, desk, month), name=f"easylocker-{month:%Y-%m}.csv"
    )


class PortalFileBody(RequestModel):
    month: str = Field(pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$", description="As 2026-12.")
    text: str = Field(
        min_length=1,
        max_length=MOST_CHARACTERS,
        description="The CSV file as text. Names and phones in it are not kept.",
    )


class PortalFileItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    month: date
    lines: int
    repeated: int = Field(description="Rows that were there twice, counted once.")
    not_completed: int
    is_unbroken: bool = Field(
        description="Each balance follows from the one before. False: a row is missing or was"
        " changed, or there is no balance. Then the file closes no difference."
    )
    begins_at: datetime
    ends_at: datetime
    read_by_id: UUID | None
    read_by_name: str | None
    differences: int
    open_differences: int
    created_at: datetime


class PortalFileView(PortalFileItem, ReadView):
    pass


class PortalFilePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[PortalFileItem]
    next_cursor: str | None


@finance_router.get(
    "/portal-statements",
    response_model=PortalFilePage,
    dependencies=[requires(Permission.PAYMENTS_READ)],
)
def list_portal_files(reads: SignedInReads, paging: Paging) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: portal_queries(session, reads.names_of).page(actor, paging),
        view=PortalFilePage,
    )


@finance_router.post(
    "/portal-statements",
    status_code=201,
    response_model=PortalFileView,
    dependencies=[requires(Permission.PAYMENTS_SETTLE)],
)
@replays(BY_ID)
def read_portal_file(body: PortalFileBody, writes: SignedInWrites, desk: Desk) -> Any:
    """The statement that you exported from M-Pesa's portal, for one month. All of it is taken or
    nothing: `portal_wrong_month`, `portal_unreadable_rows` and others name rows in
    `details.rows`. The same file again changes nothing. It never makes, places or returns money;
    it shows where to look."""
    file = PortalFile(date.fromisoformat(f"{body.month}-01"), body.text)

    def shown(uow: UnitOfWork, statement_id: UUID) -> Any:
        return portal_queries(uow.session, writes.names_of).one(uow.context.actor, statement_id)

    return writes.run(
        lambda uow: shown(uow, reading_portal(uow, desk).take(file)),
        permit=lambda uow: reading_portal(uow, desk).permit(),
        view=PortalFileView,
        status_code=201,
        reload=lambda uow, kept: shown(uow, UUID(kept["id"])),
    )
