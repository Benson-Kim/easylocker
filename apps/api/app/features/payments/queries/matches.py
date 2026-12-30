"""The daily match, for finance."""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.features.payments.domain.matching import Difference, Finding
from app.features.payments.policy import PaymentPolicy
from app.features.payments.tables import (
    DailyMatchRow,
    MatchDifferenceRow,
    PaymentRow,
    PayoutOrderRow,
    ReceivedMoneyRow,
    RefundOrderRow,
)
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()


@dataclass(frozen=True)
class MatchedDay:
    """`lines` are what M-Pesa's list showed us that day and `payments` what we counted. They differ
    around midnight; what matters is `differences`."""

    id: UUID
    day: date
    is_whole: bool
    lines: int
    lines_total: Decimal
    payments: int
    payments_total: Decimal
    refunds: int
    refunds_total: Decimal
    differences: int
    open_differences: int
    created_at: datetime


@dataclass(frozen=True)
class DifferenceCard:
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
    receipt: str | None = field(repr=False)
    """What to look for in the portal."""
    recorded_by_id: UUID | None
    recorded_by_name: str | None
    """Who wrote the return down, and so does not look at it."""
    finding: Finding | None
    found_by_name: str | None
    found_at: datetime | None
    closed_at: datetime | None


@dataclass(frozen=True)
class OfOneKind:
    kind: Difference
    open: int
    late: int
    wrong: int


class MatchQueries:
    def __init__(
        self, session: Session, policy: PaymentPolicy, names_of: NamesOf, now: datetime
    ) -> None:
        self._session = session
        self._policy = policy
        self._names_of = names_of
        self._now = now

    def days(self, actor: Actor, paging: PageRequest) -> Page[MatchedDay]:
        self._policy.read_all(actor)
        row, other = DailyMatchRow, MatchDifferenceRow
        page = fetch_page(
            self._session,
            select(row),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
        )
        counted = (
            select(
                other.daily_match_id,
                func.count(),
                func.count().filter(other.closed_at.is_(None)),
            )
            .where(other.daily_match_id.in_([match.id for match in page.items]))
            .group_by(other.daily_match_id)
        )
        found = {day_id: (every, still) for day_id, every, still in self._session.execute(counted)}
        days = [
            MatchedDay(
                match.id,
                match.day,
                match.is_whole,
                match.lines,
                match.lines_total,
                match.payments,
                match.payments_total,
                match.refunds,
                match.refunds_total,
                *found.get(match.id, (0, 0)),
                match.created_at,
            )
            for match in page.items
        ]
        return Page(days, page.next_cursor)

    def summary(self, actor: Actor) -> list[OfOneKind]:
        """In the order in which to look."""
        self._policy.read_all(actor)
        row = MatchDifferenceRow
        counted = (
            select(
                row.kind,
                func.count(),
                func.count().filter(row.due_at < self._now),
                func.count().filter(row.finding == Finding.WRONG.value),
            )
            .where(row.closed_at.is_(None))
            .group_by(row.kind)
        )
        found = {kind: counts for kind, *counts in self._session.execute(counted)}
        return [OfOneKind(kind, *found.get(kind.value, (0, 0, 0))) for kind in Difference]

    def differences(
        self, actor: Actor, paging: PageRequest, kind: Difference | None, *, is_open: bool
    ) -> Page[DifferenceCard]:
        self._policy.read_all(actor)
        row = MatchDifferenceRow
        wanted = select(row).where(
            row.closed_at.is_(None) if is_open else row.closed_at.is_not(None)
        )
        if kind is not None:
            wanted = wanted.where(row.kind == kind.value)
        page = fetch_page(
            self._session,
            wanted,
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=is_open,
        )
        return Page(self._cards(page.items), page.next_cursor)

    def _cards(self, rows: Sequence[MatchDifferenceRow]) -> list[DifferenceCard]:
        orders = self._orders([row.refund_order_id for row in rows if row.refund_order_id])
        money = self._received([row.received_money_id for row in rows if row.received_money_id])
        paid = {row.payment_id for row in rows} | {one.payment_id for one in orders.values()}
        payments = self._payments([one for one in paid if one is not None])
        days = self._days({row.daily_match_id for row in rows})
        payouts = self._payouts([row.payout_order_id for row in rows if row.payout_order_id])
        recorders = [one.returned_by_id for one in orders.values()]
        recorders += [one.returned_by_id for one in payouts.values()]
        people = {*recorders, *(row.found_by_id for row in rows)}
        names = self._names_of(self._session, [one for one in people if one is not None])
        cards = []
        for row in rows:
            order = orders.get(row.refund_order_id) if row.refund_order_id else None
            came = money.get(row.received_money_id) if row.received_money_id else None
            payment_id = order.payment_id if order else row.payment_id
            payment = payments.get(payment_id) if payment_id else None
            payout = payouts.get(row.payout_order_id) if row.payout_order_id else None
            by_hand = order or payout
            recorder = by_hand.returned_by_id if by_hand else None
            cards.append(
                DifferenceCard(
                    id=row.id,
                    kind=Difference(row.kind),
                    day=days[row.daily_match_id],
                    ours=row.ours,
                    theirs=row.theirs,
                    currency=row.currency,
                    created_at=row.created_at,
                    due_at=row.due_at,
                    is_late=row.closed_at is None and row.due_at < self._now,
                    seller_id=payment.organisation_id
                    if payment
                    else payout.organisation_id
                    if payout
                    else None,
                    bill_id=payment.subject_id if payment else None,
                    payment_id=payment.id if payment else None,
                    received_id=row.received_money_id,
                    refund_id=row.refund_order_id,
                    payout_id=row.payout_order_id,
                    receipt=_receipt(by_hand, came, payment),
                    recorded_by_id=recorder,
                    recorded_by_name=names.get(recorder) if recorder else None,
                    finding=Finding(row.finding) if row.finding else None,
                    found_by_name=names.get(row.found_by_id) if row.found_by_id else None,
                    found_at=row.found_at,
                    closed_at=row.closed_at,
                )
            )
        return cards

    def _orders(self, ids: Collection[UUID]) -> Mapping[UUID, RefundOrderRow]:
        rows = self._session.scalars(select(RefundOrderRow).where(RefundOrderRow.id.in_(ids)))
        return {row.id: row for row in rows}

    def _payouts(self, ids: Collection[UUID]) -> Mapping[UUID, PayoutOrderRow]:
        row = PayoutOrderRow
        rows = self._session.scalars(within(select(row).where(row.id.in_(ids)), row, EVERYONE))
        return {one.id: one for one in rows}

    def _received(self, ids: Collection[UUID]) -> Mapping[UUID, ReceivedMoneyRow]:
        rows = self._session.scalars(select(ReceivedMoneyRow).where(ReceivedMoneyRow.id.in_(ids)))
        return {row.id: row for row in rows}

    def _payments(self, ids: Collection[UUID]) -> Mapping[UUID, PaymentRow]:
        statement = within(select(PaymentRow).where(PaymentRow.id.in_(ids)), PaymentRow, EVERYONE)
        return {row.id: row for row in self._session.scalars(statement)}

    def _days(self, ids: Collection[UUID]) -> Mapping[UUID, date]:
        row = DailyMatchRow
        found = self._session.execute(select(row.id, row.day).where(row.id.in_(ids)))
        return {match_id: day for match_id, day in found}


def _receipt(
    order: RefundOrderRow | PayoutOrderRow | None,
    money: ReceivedMoneyRow | None,
    payment: PaymentRow | None,
) -> str | None:
    if order is not None:
        return order.receipt
    if money is not None:
        return money.receipt
    return (payment.confirmed_receipt or payment.reported_receipt) if payment else None
