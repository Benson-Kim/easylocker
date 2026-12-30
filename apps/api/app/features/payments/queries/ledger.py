"""A month of all sellers for the accountant. It has no phone number and nothing that a payer typed,
and it does not say whose money a part is: ADR 0024 leaves that open."""

import csv
import io
from collections.abc import Callable, Collection, Iterator, Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, literal, null, select, union_all
from sqlalchemy.orm import Session

from app.features.parcels.queries import parcel_labels
from app.features.payments.domain.matching import ZONE, begins, month_after
from app.features.payments.policy import PaymentPolicy
from app.features.payments.tables import (
    FeeBillLineRow,
    FeeBillPartRow,
    FeeBillRow,
    PaymentRow,
    PayoutOrderRow,
    ReceivedMoneyRow,
    RefundOrderRow,
)
from app.shared.errors import Conflict
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
MOST_ROWS = 100_000
AT_ONCE = 1000
HEADINGS = (
    "date",
    "time",
    "kind",
    "what_for",
    "amount",
    "currency",
    "receipt",
    "bill",
    "parcel",
    "seller",
    "seller_id",
)
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")

SellerNames = Callable[[Session, Collection[UUID]], Mapping[UUID, str]]


class LedgerQueries:
    def __init__(self, session: Session, policy: PaymentPolicy, names_of: SellerNames) -> None:
        self._session = session
        self._policy = policy
        self._names_of = names_of

    def file(self, actor: Actor, first: date) -> str:
        """Every movement of the month, the oldest first. What went out is below zero, so the sum
        of the column is what is left."""
        self._policy.read_all(actor)
        rows = _movements(first).subquery()
        count = self._session.scalar(select(func.count()).select_from(rows)) or 0
        if count > MOST_ROWS:
            raise Conflict("This month is too long for one file.", code="too_many_rows")
        found = self._session.execute(select(rows).order_by(rows.c.at, rows.c.id, rows.c.place))
        written = io.StringIO()
        writer = csv.writer(written)
        writer.writerow(HEADINGS)
        for group in found.partitions(AT_ONCE):
            writer.writerows(self._shown(group))
        return written.getvalue()

    def _shown(self, rows: Collection[Any]) -> Iterator[list[str]]:
        names = self._names_of(self._session, {row.seller_id for row in rows if row.seller_id})
        parcels = {row.parcel_id for row in rows if row.parcel_id}
        labels = parcel_labels(self._session, EVERYONE, parcels)
        for row in rows:
            at: datetime = row.at.astimezone(ZONE)
            label = labels.get(row.parcel_id) if row.parcel_id else None
            amount: Decimal = -row.amount if row.is_out else row.amount
            yield [
                f"{at:%Y-%m-%d}",
                f"{at:%H:%M:%S}",
                row.kind,
                _text(row.what_for or ""),
                f"{amount:.2f}",
                row.currency,
                _text(row.receipt or ""),
                _text(row.bill or ""),
                _text(label.tracking_number if label else ""),
                _text(names.get(row.seller_id, "") if row.seller_id else ""),
                str(row.seller_id or ""),
            ]


def _text(value: str) -> str:
    """A name that begins like a formula would be run by the program that opens the file."""
    clean = " ".join(value.split())
    return f"'{clean}" if clean.startswith(FORMULA_STARTS) else clean


def _movements(first: date) -> Any:
    begin, end = begins(first), begins(month_after(first))
    paid, bill, line, part = PaymentRow, FeeBillRow, FeeBillLineRow, FeeBillPartRow
    receipt = func.coalesce(paid.confirmed_receipt, paid.reported_receipt)
    came = (paid.direction == "in", paid.confirmed_at >= begin, paid.confirmed_at < end)
    prices = (
        select(
            part.id.label("id"),
            paid.confirmed_at.label("at"),
            literal("paid").label("kind"),
            part.label.label("what_for"),
            part.amount.label("amount"),
            literal(False).label("is_out"),
            paid.currency.label("currency"),
            receipt.label("receipt"),
            bill.reference.label("bill"),
            line.parcel_id.label("parcel_id"),
            paid.organisation_id.label("seller_id"),
            part.place.label("place"),
        )
        .join(bill, bill.paid_by_payment_id == paid.id)
        .join(line, line.fee_bill_id == bill.id)
        .join(part, part.fee_bill_line_id == line.id)
        .where(*came, part.amount > 0)
    )
    counts = within(select(bill.id).where(bill.paid_by_payment_id == paid.id), bill, EVERYONE)
    not_used = select(
        paid.id,
        paid.confirmed_at,
        literal("not_used"),
        null(),
        func.coalesce(paid.confirmed_amount, paid.amount),
        literal(False),
        paid.currency,
        receipt,
        paid.account_reference,
        null(),
        paid.organisation_id,
        literal(0),
    ).where(*came, ~exists(counts))
    order = RefundOrderRow
    given_back = (
        select(
            paid.id,
            paid.settled_at,
            literal("given_back"),
            order.reason,
            paid.amount,
            literal(True),
            paid.currency,
            receipt,
            paid.account_reference,
            order.parcel_id,
            paid.organisation_id,
            literal(0),
        )
        .outerjoin(order, order.id == paid.id)
        .where(
            paid.kind == "refund",
            paid.status == "paid",
            paid.settled_at >= begin,
            paid.settled_at < end,
        )
    )
    money = ReceivedMoneyRow
    nobodys = select(
        money.id,
        money.listed_at,
        literal("no_booking"),
        null(),
        money.amount,
        literal(False),
        money.currency,
        money.receipt,
        null(),
        null(),
        null(),
        literal(0),
    ).where(money.listed_at >= begin, money.listed_at < end, money.payment_id.is_(None))
    nobodys_back = select(
        order.id,
        order.ended_at,
        literal("given_back"),
        order.reason,
        order.amount,
        literal(True),
        order.currency,
        order.receipt,
        null(),
        null(),
        null(),
        literal(0),
    ).where(
        order.received_money_id.is_not(None),
        order.standing == "done",
        order.ended_at >= begin,
        order.ended_at < end,
    )
    payout = PayoutOrderRow
    claims = select(
        payout.id,
        payout.ended_at,
        literal("claim_paid"),
        null(),
        payout.amount,
        literal(True),
        payout.currency,
        payout.receipt,
        null(),
        payout.parcel_id,
        payout.organisation_id,
        literal(0),
    ).where(payout.standing == "done", payout.ended_at >= begin, payout.ended_at < end)
    each = (prices, not_used, given_back, nobodys, nobodys_back, claims)
    return union_all(*(_reaching(one) for one in each))


def _reaching(statement: Any) -> Any:
    for table in (PaymentRow, FeeBillRow, FeeBillLineRow, PayoutOrderRow):
        statement = within(statement, table, EVERYONE)
    return statement
