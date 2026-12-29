"""What a seller paid us in a month and what went back. It is no invoice, and it says nothing about
whose money the parts are: ADR 0024 leaves that open."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, literal, null, select, tuple_, union_all
from sqlalchemy.orm import Session

from app.features.parcels.queries import parcel_labels
from app.features.payments.domain.matching import begins, month_after
from app.features.payments.policy import PaymentPolicy
from app.features.payments.tables import (
    DailyMatchRow,
    FeeBillLineRow,
    FeeBillPartRow,
    FeeBillRow,
    PaymentRow,
    RefundOrderRow,
)
from app.shared.errors import NotFound, ValidationFailed
from app.shared.pagination import MAX_LIMIT, Cursor, Page, PageRequest
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
NOTHING = Decimal("0.00")
CAME = func.coalesce(PaymentRow.confirmed_amount, PaymentRow.amount)


class LineKind(str, Enum):
    PAID = "paid"
    NOT_USED = "not_used"
    """It came and paid no bill: twice, too late, or another amount. It goes back, or pays one."""
    GIVEN_BACK = "given_back"


@dataclass(frozen=True)
class Part:
    label: str
    amount: Decimal


@dataclass(frozen=True)
class StatementLine:
    id: UUID
    created_at: datetime
    kind: LineKind
    amount: Decimal
    receipt: str | None = field(repr=False)
    parcel_id: UUID | None
    tracking_number: str | None
    parts: list[Part]


@dataclass(frozen=True)
class Statement:
    """`remains` is what came less what went back in the month. It can be below zero, when money of
    an earlier month went back."""

    seller_id: UUID
    month: str
    begins_on: date
    ends_before: date
    is_closed: bool
    currency: str
    paid: Decimal
    not_used: Decimal
    given_back: Decimal
    remains: Decimal
    parts: list[Part]


class StatementQueries:
    def __init__(self, session: Session, policy: PaymentPolicy) -> None:
        self._session = session
        self._policy = policy

    def one(
        self, actor: Actor, first: date, seller_id: UUID | None, now: datetime, currency: str
    ) -> Statement:
        seller = self._seller(actor, seller_id)
        lines = self._lines(seller, first).subquery()
        summed = select(lines.c.kind, func.sum(lines.c.amount)).group_by(lines.c.kind)
        totals: dict[str, Decimal] = {kind: total for kind, total in self._session.execute(summed)}
        paid, unused, back = (totals.get(kind.value, NOTHING) for kind in LineKind)
        after = month_after(first)
        return Statement(
            seller,
            f"{first:%Y-%m}",
            first,
            after,
            self._is_closed(after, now),
            currency,
            paid,
            unused,
            back,
            paid + unused - back,
            self._parts(seller, first),
        )

    def lines(
        self, actor: Actor, first: date, seller_id: UUID | None, paging: PageRequest
    ) -> Page[StatementLine]:
        """The oldest first, like a statement on paper."""
        lines = self._lines(self._seller(actor, seller_id), first).subquery()
        here = tuple_(lines.c.at, lines.c.id)
        wanted = select(lines).order_by(lines.c.at, lines.c.id)
        if paging.cursor is not None:
            after = Cursor.decode(paging.cursor)
            wanted = wanted.where(here > tuple_(literal(after.created_at), literal(after.row_id)))
        limit = max(1, min(paging.limit, MAX_LIMIT))
        rows = self._session.execute(wanted.limit(limit + 1)).all()
        shown, more = rows[:limit], len(rows) > limit
        numbers = parcel_labels(
            self._session, EVERYONE, [row.parcel_id for row in shown if row.parcel_id]
        )
        parts = self._parts_of([row.id for row in shown if row.kind == LineKind.PAID.value])
        items = [
            StatementLine(
                row.id,
                row.at,
                LineKind(row.kind),
                row.amount,
                row.receipt,
                row.parcel_id,
                numbers[row.parcel_id].tracking_number if row.parcel_id in numbers else None,
                parts.get(row.id, []),
            )
            for row in shown
        ]
        cursor = Cursor(items[-1].created_at, items[-1].id).encode() if more else None
        return Page(items, cursor)

    def _seller(self, actor: Actor, seller_id: UUID | None) -> UUID:
        """A seller reads their own. Our staff say whose they want."""
        scope = self._policy.read(actor)
        seller = seller_id or scope.organisation_id
        if seller is None:
            raise ValidationFailed("Say which seller's statement.", code="which_seller")
        if not scope.covers(seller):
            raise NotFound("This was not found.")
        return seller

    def _is_closed(self, after: date, now: datetime) -> bool:
        """The month is over, and its last day was matched with the provider's list."""
        matched = select(DailyMatchRow.id).where(DailyMatchRow.day >= after - timedelta(days=1))
        return now >= begins(after) and self._session.scalar(select(exists(matched))) is True

    def _lines(self, seller: UUID, first: date) -> Any:
        paid, bill, line = PaymentRow, FeeBillRow, FeeBillLineRow
        order = RefundOrderRow
        begin, end = begins(first), begins(month_after(first))
        receipt = func.coalesce(paid.confirmed_receipt, paid.reported_receipt)
        came = (
            paid.organisation_id == seller,
            paid.direction == "in",
            paid.confirmed_at >= begin,
            paid.confirmed_at < end,
        )
        for_parcels = (
            select(
                line.id.label("id"),
                paid.confirmed_at.label("at"),
                literal(LineKind.PAID.value).label("kind"),
                line.amount.label("amount"),
                receipt.label("receipt"),
                line.parcel_id.label("parcel_id"),
            )
            .join(bill, bill.paid_by_payment_id == paid.id)
            .join(line, line.fee_bill_id == bill.id)
            .where(*came)
        )
        pays_one = within(select(bill.id).where(bill.paid_by_payment_id == paid.id), bill, EVERYONE)
        for_nothing = select(
            paid.id,
            paid.confirmed_at,
            literal(LineKind.NOT_USED.value),
            CAME,
            receipt,
            null(),
        ).where(*came, ~exists(pays_one))
        gone = (
            select(
                paid.id,
                paid.settled_at,
                literal(LineKind.GIVEN_BACK.value),
                paid.amount,
                receipt,
                order.parcel_id,
            )
            .outerjoin(order, order.id == paid.id)
            .where(
                paid.organisation_id == seller,
                paid.direction == "out",
                paid.status == "paid",
                paid.settled_at >= begin,
                paid.settled_at < end,
            )
        )
        return union_all(*(self._reaching(one) for one in (for_parcels, for_nothing, gone)))

    def _reaching(self, statement: Any) -> Any:
        """The seller is in the conditions of each."""
        for table in (PaymentRow, FeeBillRow, FeeBillLineRow):
            statement = within(statement, table, EVERYONE)
        return statement

    def _parts(self, seller: UUID, first: date) -> list[Part]:
        """What the paid prices are made of. What went back is not split."""
        part, line, bill, paid = FeeBillPartRow, FeeBillLineRow, FeeBillRow, PaymentRow
        statement = (
            select(part.label, func.sum(part.amount))
            .join(line, line.id == part.fee_bill_line_id)
            .join(bill, bill.id == line.fee_bill_id)
            .join(paid, paid.id == bill.paid_by_payment_id)
            .where(
                paid.organisation_id == seller,
                paid.confirmed_at >= begins(first),
                paid.confirmed_at < begins(month_after(first)),
            )
            .group_by(part.label)
            .order_by(func.min(part.place), part.label)
        )
        return [
            Part(label, total) for label, total in self._session.execute(self._reaching(statement))
        ]

    def _parts_of(self, line_ids: Collection[UUID]) -> Mapping[UUID, list[Part]]:
        row = FeeBillPartRow
        statement = select(row).where(row.fee_bill_line_id.in_(line_ids)).order_by(row.place)
        found: dict[UUID, list[Part]] = {}
        for part in self._session.scalars(statement):
            found.setdefault(part.fee_bill_line_id, []).append(Part(part.label, part.amount))
        return found
