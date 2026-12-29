from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, exists, or_, select
from sqlalchemy.orm import Session

from app.features.parcels.queries import (
    UnpaidParcel,
    parcel_labels,
    unpaid_parcels,
    unpaid_total,
)
from app.features.payments.domain.bill import BillStatus
from app.features.payments.domain.progress import BillState, Progress, progress_of
from app.features.payments.domain.provider import Because
from app.features.payments.domain.terms import SubjectKind
from app.features.payments.policy import PaymentPolicy
from app.features.payments.rows import payment_of
from app.features.payments.tables import FeeBillLineRow, FeeBillRow, PaymentRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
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


def unasked_payments(session: Session, now: datetime, limit: int) -> Sequence[UUID]:
    row = PaymentRow
    due = select(row.id).where(
        row.query_due,
        or_(
            row.next_query_at <= now - OVERDUE,
            and_(row.next_query_at.is_(None), row.updated_at <= now - OVERDUE),
        ),
        ~row.cases_raised.contains(["unresolved"]),
    )
    ordered = within(due, row, EVERYONE).order_by(row.next_query_at.nulls_first(), row.id)
    return session.scalars(ordered.limit(limit)).all()
