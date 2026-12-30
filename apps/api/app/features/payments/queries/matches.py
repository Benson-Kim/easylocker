"""The daily match, for finance."""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.features.payments.domain.matching import Difference, Finding, day_of
from app.features.payments.domain.portal import PortalKind
from app.features.payments.policy import PaymentPolicy
from app.features.payments.tables import (
    DailyMatchRow,
    MatchDifferenceRow,
    PaymentRow,
    PayoutOrderRow,
    PortalLineRow,
    PortalStatementRow,
    ReceivedMoneyRow,
    RefundOrderRow,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
ONE_DAY = timedelta(days=1)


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
    portal_line_id: UUID | None
    portal_kind: PortalKind | None
    about_receipt: str | None = field(repr=False)
    """The payment that a reversal in the portal takes back."""
    in_portal: bool | None
    """Whether a file of the portal has this return. None when none was read for that day."""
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
        found = {
            day_id: (every, still)
            for day_id, every, still in self._session.execute(counted)
            if day_id is not None
        }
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
        days = self._days({row.daily_match_id for row in rows if row.daily_match_id})
        lines = self._lines([row.portal_line_id for row in rows if row.portal_line_id])
        named = self._named([line.about_receipt for line in lines.values() if line.about_receipt])
        in_portal = self._in_portal(rows)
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
            line = lines.get(row.portal_line_id) if row.portal_line_id else None
            if line is not None and line.about_receipt:
                payment = named.get(line.about_receipt)
            payout = payouts.get(row.payout_order_id) if row.payout_order_id else None
            by_hand = order or payout
            recorder = by_hand.returned_by_id if by_hand else None
            cards.append(
                DifferenceCard(
                    id=row.id,
                    kind=Difference(row.kind),
                    day=days[row.daily_match_id]
                    if row.daily_match_id
                    else day_of(line.at if line else row.created_at),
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
                    portal_line_id=row.portal_line_id,
                    portal_kind=PortalKind(line.kind) if line else None,
                    about_receipt=line.about_receipt if line else None,
                    in_portal=in_portal.get(row.id),
                    receipt=line.receipt if line else _receipt(by_hand, came, payment),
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

    def _lines(self, ids: Collection[UUID]) -> Mapping[UUID, PortalLineRow]:
        rows = self._session.scalars(select(PortalLineRow).where(PortalLineRow.id.in_(ids)))
        return {row.id: row for row in rows}

    def _named(self, receipts: Collection[str]) -> Mapping[str, PaymentRow]:
        row = PaymentRow
        wanted = select(row).where(row.confirmed_receipt.in_(receipts), row.direction == "in")
        found = self._session.scalars(within(wanted, row, EVERYONE))
        return {one.confirmed_receipt: one for one in found if one.confirmed_receipt}

    def _in_portal(self, rows: Sequence[MatchDifferenceRow]) -> Mapping[UUID, bool]:
        """Of returns and payouts by hand only."""
        line, file = PortalLineRow, PortalStatementRow
        found: dict[UUID, bool] = {}
        orders = self._orders([row.refund_order_id for row in rows if row.refund_order_id])
        payouts = self._payouts([row.payout_order_id for row in rows if row.payout_order_id])
        by_hand: dict[UUID, RefundOrderRow | PayoutOrderRow] = {**orders, **payouts}
        receipts = [one.receipt for one in by_hand.values() if one.receipt]
        shown = set(
            self._session.scalars(
                select(line.receipt).where(line.receipt.in_(receipts), line.is_out)
            )
        )
        for row in rows:
            order = by_hand.get(row.refund_order_id or row.payout_order_id or row.id)
            if order is None or order.ended_at is None:
                continue
            read = select(file.id).where(
                file.begins_at <= order.ended_at - ONE_DAY, file.ends_at >= order.ended_at
            )
            if order.receipt in shown:
                found[row.id] = True
            elif self._session.scalar(select(exists(read))):
                found[row.id] = False
        return found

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


@dataclass(frozen=True)
class PortalCard:
    id: UUID
    month: date
    lines: int
    repeated: int
    not_completed: int
    is_unbroken: bool
    begins_at: datetime
    ends_at: datetime
    read_by_id: UUID | None
    read_by_name: str | None
    differences: int
    open_differences: int
    created_at: datetime


class PortalQueries:
    def __init__(self, session: Session, policy: PaymentPolicy, names_of: NamesOf) -> None:
        self._session = session
        self._policy = policy
        self._names_of = names_of

    def page(self, actor: Actor, paging: PageRequest) -> Page[PortalCard]:
        self._policy.read_all(actor)
        row = PortalStatementRow
        page = fetch_page(
            self._session,
            select(row),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
        )
        return Page(self._cards(page.items), page.next_cursor)

    def one(self, actor: Actor, statement_id: UUID) -> PortalCard:
        self._policy.read_all(actor)
        row = self._session.get(PortalStatementRow, statement_id)
        if row is None:
            raise NotFound("This was not found.")
        return self._cards([row])[0]

    def _cards(self, rows: Sequence[PortalStatementRow]) -> list[PortalCard]:
        line, other = PortalLineRow, MatchDifferenceRow
        counted = (
            select(
                line.portal_statement_id,
                func.count(),
                func.count().filter(other.closed_at.is_(None)),
            )
            .join(other, other.portal_line_id == line.id)
            .where(line.portal_statement_id.in_([row.id for row in rows]))
            .group_by(line.portal_statement_id)
        )
        found = {
            file_id: (every, still) for file_id, every, still in self._session.execute(counted)
        }
        names = self._names_of(self._session, [row.read_by_id for row in rows if row.read_by_id])
        return [
            PortalCard(
                row.id,
                row.month,
                row.lines,
                row.repeated,
                row.not_completed,
                row.is_unbroken,
                row.begins_at,
                row.ends_at,
                row.read_by_id,
                names.get(row.read_by_id) if row.read_by_id else None,
                *found.get(row.id, (0, 0)),
                row.created_at,
            )
            for row in rows
        ]
