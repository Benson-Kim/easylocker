from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from itertools import pairwise
from uuid import UUID

from sqlalchemy import ColumnElement, and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.features.parcels.queries import (
    UnpaidParcel,
    parcel_labels,
    parcels_numbered,
    unpaid_parcels,
    unpaid_total,
)
from app.features.payments.domain.bill import BillStatus
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.progress import BillState, Progress, progress_of
from app.features.payments.domain.provider import Because
from app.features.payments.domain.terms import PaymentMethod, SubjectKind
from app.features.payments.policy import PaymentPolicy
from app.features.payments.tables import (
    FeeBillLineRow,
    FeeBillRow,
    FinanceCaseRow,
    PaymentRow,
    ProviderSweepRow,
    ReceivedMoneyRow,
    payment_of,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within
from easylocker_rules import parse_tracking_number

EVERYONE = Scope.all_organisations()
LIST_REACHES_BACK = timedelta(hours=47)
GAPS_LOOKED_FOR = 1000
OVERDUE = timedelta(minutes=2)
"""A question that nobody has asked by then was lost on its way to the worker."""


@dataclass(frozen=True)
class BillPart:
    parcel_id: UUID
    tracking_number: str
    amount: Decimal


@dataclass(frozen=True)
class ByHand:
    """How to pay without a prompt: our PayBill, and what to type as the account."""

    paybill: str
    account: str
    amount: Decimal


@dataclass(frozen=True)
class BillCard:
    id: UUID
    seller_id: UUID
    amount: Decimal
    currency: str
    state: BillState
    because: Because | None
    may_ask_again: bool
    by_hand: ByHand | None
    phone_ends_in: str | None
    asked_at: datetime | None
    paid_at: datetime | None
    created_at: datetime
    parcels: list[BillPart] = field(default_factory=list)


@dataclass(frozen=True)
class DueCard:
    """A parcel that does not travel before its fee is paid. `bill` is the one it is on, if any."""

    id: UUID
    tracking_number: str
    recipient_name: str = field(repr=False)
    amount: Decimal
    currency: str
    created_at: datetime
    bill: BillCard | None


@dataclass(frozen=True)
class DuePage:
    items: list[DueCard]
    next_cursor: str | None
    count: int
    total: Decimal


class FeeQueries:
    def __init__(self, session: Session, policy: PaymentPolicy, paybill: str | None) -> None:
        self._session = session
        self._policy = policy
        self._paybill = paybill

    def due(self, actor: Actor, paging: PageRequest) -> DuePage:
        scope = self._policy.read(actor)
        page = unpaid_parcels(self._session, scope, paging)
        bills = self._bills_of(page.items)
        count, total = unpaid_total(self._session, scope)
        items = [
            DueCard(
                parcel.id,
                parcel.tracking_number,
                parcel.recipient_name,
                parcel.amount,
                parcel.currency,
                parcel.created_at,
                bills.get(parcel.id),
            )
            for parcel in page.items
        ]
        return DuePage(items, page.next_cursor, count, total)

    def bills(self, actor: Actor, paging: PageRequest) -> Page[BillCard]:
        row = FeeBillRow
        statement = within(select(row), row, self._policy.read(actor))
        page = fetch_page(
            self._session,
            statement,
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
        )
        return Page(self._cards(page.items), page.next_cursor)

    def bill(self, actor: Actor, bill_id: UUID) -> BillCard:
        row = FeeBillRow
        statement = within(select(row).where(row.id == bill_id), row, self._policy.read(actor))
        found = self._session.scalars(statement).one_or_none()
        if found is None:
            raise NotFound("This bill was not found.", code="bill_not_found")
        return self._cards([found])[0]

    def _bills_of(self, parcels: Sequence[UnpaidParcel]) -> Mapping[UUID, BillCard]:
        line, bill = FeeBillLineRow, FeeBillRow
        held = within(
            select(line.parcel_id, line.fee_bill_id).where(
                line.parcel_id.in_([parcel.id for parcel in parcels]), line.is_held
            ),
            line,
            EVERYONE,
        )
        on = {parcel_id: bill_id for parcel_id, bill_id in self._session.execute(held)}
        rows = self._session.scalars(
            within(select(bill).where(bill.id.in_(set(on.values()))), bill, EVERYONE)
        ).all()
        cards = {card.id: card for card in self._cards(rows)}
        return {parcel_id: cards[bill_id] for parcel_id, bill_id in on.items()}

    def _cards(self, rows: Sequence[FeeBillRow]) -> list[BillCard]:
        """The caller has checked who may read these bills."""
        ids = [row.id for row in rows]
        payments = self._payments_of(ids)
        parts = self._parts_of(ids)
        return [self._card(row, payments[row.id], parts[row.id]) for row in rows]

    def _payments_of(self, bill_ids: Collection[UUID]) -> Mapping[UUID, list[PaymentRow]]:
        row = PaymentRow
        statement = select(row).where(
            row.subject_kind == SubjectKind.FEE_BILL.value,
            row.subject_id.in_(bill_ids),
            row.direction == "in",
        )
        found: dict[UUID, list[PaymentRow]] = {bill_id: [] for bill_id in bill_ids}
        ordered = within(statement, row, EVERYONE).order_by(row.created_at, row.id)
        for payment in self._session.scalars(ordered):
            found[payment.subject_id].append(payment)
        return found

    def _parts_of(self, bill_ids: Collection[UUID]) -> Mapping[UUID, list[BillPart]]:
        row = FeeBillLineRow
        statement = within(select(row).where(row.fee_bill_id.in_(bill_ids)), row, EVERYONE)
        lines = self._session.scalars(statement.order_by(row.created_at, row.id)).all()
        labels = parcel_labels(self._session, EVERYONE, [line.parcel_id for line in lines])
        found: dict[UUID, list[BillPart]] = {bill_id: [] for bill_id in bill_ids}
        for line in lines:
            number = labels[line.parcel_id].tracking_number
            found[line.fee_bill_id].append(BillPart(line.parcel_id, number, line.amount))
        return found

    def _card(
        self, row: FeeBillRow, payments: Sequence[PaymentRow], parts: list[BillPart]
    ) -> BillCard:
        progress = progress_of(BillStatus(row.status), [payment_of(one) for one in payments])
        last = payments[-1] if payments else None
        return BillCard(
            id=row.id,
            seller_id=row.organisation_id,
            amount=row.amount,
            currency=row.currency,
            state=progress.state,
            because=progress.because,
            may_ask_again=progress.may_ask_again,
            by_hand=self._by_hand(row, progress),
            phone_ends_in=last.payer_phone[-2:] if last and last.payer_phone else None,
            asked_at=last.created_at if last else None,
            paid_at=row.ended_at if row.status == BillStatus.PAID.value else None,
            created_at=row.created_at,
            parcels=parts,
        )

    def _by_hand(self, row: FeeBillRow, progress: Progress) -> ByHand | None:
        if not progress.may_pay_by_hand or self._paybill is None:
            return None
        return ByHand(self._paybill, row.reference, row.amount)


def is_fee_paid(session: Session, parcel_id: UUID) -> bool:
    """By the provider's own word. The parcel may not have heard of it yet."""
    line, bill = FeeBillLineRow, FeeBillRow
    statement = (
        select(line.id)
        .join(bill, bill.id == line.fee_bill_id)
        .where(line.parcel_id == parcel_id, line.is_held, bill.status == BillStatus.PAID.value)
    )
    scoped = within(within(statement, line, EVERYONE), bill, EVERYONE)
    return session.scalar(select(exists(scoped))) is True


def paid_for(session: Session, parcel_id: UUID, payment_id: UUID) -> tuple[Decimal, str] | None:
    """What this payment brought for this parcel."""
    line, bill = FeeBillLineRow, FeeBillRow
    statement = (
        select(line.amount, bill.currency)
        .join(bill, bill.id == line.fee_bill_id)
        .where(line.parcel_id == parcel_id, bill.paid_by_payment_id == payment_id)
    )
    scoped = within(within(statement, line, EVERYONE), bill, EVERYONE)
    found = session.execute(scoped).one_or_none()
    return (found[0], found[1]) if found else None


def waiting_payments(
    session: Session, sent_before: datetime, unknown_before: datetime, limit: int
) -> Sequence[UUID]:
    """Those that time alone changes: nobody has said anything, or it stays unknown too long."""
    row = PaymentRow
    silent = and_(
        row.status == "pending",
        or_(
            row.prompt_sent_at <= sent_before,
            and_(row.prompt_sent_at.is_(None), row.first_heard_at <= sent_before),
        ),
    )
    late = and_(
        row.status == "unknown",
        row.unknown_since <= unknown_before,
        ~row.cases_raised.contains(["unresolved"]),
    )
    statement = select(row.id).where(or_(silent, late)).order_by(row.created_at, row.id)
    return session.scalars(within(statement.limit(limit), row, EVERYONE)).all()


def unasked_payments(
    session: Session, now: datetime, most_questions: int, limit: int
) -> Sequence[UUID]:
    row = PaymentRow
    due = select(row.id).where(
        row.query_due,
        row.queries_asked < most_questions,
        or_(
            row.next_query_at <= now - OVERDUE,
            and_(row.next_query_at.is_(None), row.updated_at <= now - OVERDUE),
        ),
    )
    ordered = within(due, row, EVERYONE).order_by(row.next_query_at.nulls_first(), row.id)
    return session.scalars(ordered.limit(limit)).all()


def first_parcel_of_bill(session: Session, bill_id: UUID) -> UUID | None:
    """All of them are of one seller."""
    row = FeeBillLineRow
    statement = select(row.parcel_id).where(row.fee_bill_id == bill_id).limit(1)
    return session.scalars(within(statement, row, EVERYONE)).one_or_none()


class NextStep(str, Enum):
    """What finance can do about a case, besides giving money back."""

    ASK_AGAIN = "ask_again"
    ACCEPT = "accept"


@dataclass(frozen=True)
class CaseCard:
    id: UUID
    reason: FinanceCaseReason
    due_at: datetime
    is_late: bool
    created_at: datetime
    closed_at: datetime | None
    payment_id: UUID
    bill_id: UUID
    seller_id: UUID
    asked: Decimal
    came: Decimal | None
    currency: str
    method: PaymentMethod
    receipt: str | None = field(repr=False)
    steps: list[NextStep]


@dataclass(frozen=True)
class Meant:
    """The payer typed a parcel's number instead of the account. That is exact, and still for a
    person to decide."""

    parcel_id: UUID
    tracking_number: str
    bill_id: UUID | None


@dataclass(frozen=True)
class ReceivedCard:
    id: UUID
    receipt: str = field(repr=False)
    amount: Decimal
    currency: str
    typed_account: str = field(repr=False)
    happened_at: datetime | None
    is_listed: bool
    created_at: datetime
    meant: Meant | None


@dataclass(frozen=True)
class FinanceSummary:
    """`list_known_until` is how far we have read the provider's own list. When it stands still,
    money can have come that nobody knows of."""

    open_cases: int
    late_cases: int
    nobodys_count: int
    nobodys_total: Decimal
    list_known_until: datetime | None
    list_has_a_gap: bool


class FinanceQueries:
    """For our finance only. The policy is asked by each method."""

    def __init__(self, session: Session, policy: PaymentPolicy, now: datetime) -> None:
        self._session = session
        self._policy = policy
        self._now = now

    def cases(self, actor: Actor, paging: PageRequest, *, is_open: bool) -> Page[CaseCard]:
        self._policy.read_all(actor)
        row = FinanceCaseRow
        wanted = row.closed_at.is_(None) if is_open else row.closed_at.is_not(None)
        page = fetch_page(
            self._session,
            select(row).where(wanted),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=is_open,
        )
        payments = self._payments([case.payment_id for case in page.items])
        return Page([self._case(case, payments) for case in page.items], page.next_cursor)

    def nobodys(self, actor: Actor, paging: PageRequest) -> Page[ReceivedCard]:
        """Money that came in and that nobody has given to a bill, the oldest first."""
        self._policy.read_all(actor)
        row = ReceivedMoneyRow
        page = fetch_page(
            self._session,
            select(row).where(_is_nobodys()),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=True,
        )
        meant = self._meant([money.typed_account for money in page.items])
        cards = [
            ReceivedCard(
                money.id,
                money.receipt,
                money.amount,
                money.currency,
                money.typed_account,
                money.happened_at,
                money.listed_at is not None,
                money.created_at,
                meant.get(money.typed_account),
            )
            for money in page.items
        ]
        return Page(cards, page.next_cursor)

    def summary(self, actor: Actor) -> FinanceSummary:
        self._policy.read_all(actor)
        case, money = FinanceCaseRow, ReceivedMoneyRow
        late = func.count().filter(case.due_at < self._now)
        cases = select(func.count(), late).where(case.closed_at.is_(None))
        open_cases, late_cases = self._session.execute(cases).one()
        nobodys = select(func.count(), func.coalesce(func.sum(money.amount), 0))
        count, total = self._session.execute(nobodys.where(_is_nobodys())).one()
        known_until, has_a_gap = self._known_list()
        return FinanceSummary(open_cases, late_cases, count, Decimal(total), known_until, has_a_gap)

    def _known_list(self) -> tuple[datetime | None, bool]:
        """The list reaches back two days. When nobody read it for longer, some of it is gone."""
        row = ProviderSweepRow
        newest = select(row).where(row.finished_at.is_not(None)).order_by(row.created_at.desc())
        last = self._session.scalars(newest.limit(GAPS_LOOKED_FOR)).all()
        if not last:
            return None, False
        read = [self._now, *(sweep.created_at for sweep in last)]
        has_a_gap = any(after - before > LIST_REACHES_BACK for after, before in pairwise(read))
        return last[0].created_at, has_a_gap

    def _payments(self, ids: Collection[UUID]) -> Mapping[UUID, PaymentRow]:
        statement = within(select(PaymentRow).where(PaymentRow.id.in_(ids)), PaymentRow, EVERYONE)
        return {row.id: row for row in self._session.scalars(statement)}

    def _case(self, case: FinanceCaseRow, payments: Mapping[UUID, PaymentRow]) -> CaseCard:
        row = payments[case.payment_id]
        payment = payment_of(row)
        came = row.held_amount or row.confirmed_amount
        steps = []
        if payment.is_open:
            steps.append(NextStep.ASK_AGAIN)
        if payment.held_money == payment.terms.money and not payment.is_open:
            steps.append(NextStep.ACCEPT)
        return CaseCard(
            id=case.id,
            reason=FinanceCaseReason(case.reason),
            due_at=case.due_at,
            is_late=case.closed_at is None and case.due_at < self._now,
            created_at=case.created_at,
            closed_at=case.closed_at,
            payment_id=row.id,
            bill_id=row.subject_id,
            seller_id=row.organisation_id,
            asked=row.amount,
            came=came,
            currency=row.currency,
            method=payment.terms.method,
            receipt=payment.evidence.receipt,
            steps=steps,
        )

    def _meant(self, typed: Collection[str]) -> Mapping[str, Meant]:
        numbers = {text: number for text in typed if (number := parse_tracking_number(text))}
        parcels = parcels_numbered(self._session, set(numbers.values()))
        line = FeeBillLineRow
        held = within(
            select(line.parcel_id, line.fee_bill_id).where(
                line.parcel_id.in_(parcels.values()), line.is_held
            ),
            line,
            EVERYONE,
        )
        bills = {parcel_id: bill_id for parcel_id, bill_id in self._session.execute(held)}
        return {
            text: Meant(parcels[number], number, bills.get(parcels[number]))
            for text, number in numbers.items()
            if number in parcels
        }


def _is_nobodys() -> ColumnElement[bool]:
    row = ReceivedMoneyRow
    return and_(row.payment_id.is_(None), row.ended_at.is_(None))
