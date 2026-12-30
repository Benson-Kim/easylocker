"""Where a receipt is. For a person who has one on a phone, a statement or a letter."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.features.payments.policy import PaymentPolicy
from app.features.payments.tables import (
    PaymentRow,
    PayoutOrderRow,
    PortalLineRow,
    ReceivedMoneyRow,
    RefundOrderRow,
)
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
MOST = 20


class Whereabouts(str, Enum):
    PAID_A_BILL = "payment"
    CAME_IN = "received"
    GAVE_BACK = "refund"
    PAID_OUT = "payout"
    IN_THE_PORTAL = "portal"


@dataclass(frozen=True)
class FoundReceipt:
    """`id` is that of the payment, the received money, the refund, the payout or the line."""

    where: Whereabouts
    id: UUID
    receipt: str = field(repr=False)
    amount: Decimal
    currency: str
    at: datetime
    status: str | None
    seller_id: UUID | None
    bill_id: UUID | None


class ReceiptQueries:
    def __init__(self, session: Session, policy: PaymentPolicy) -> None:
        self._session = session
        self._policy = policy

    def find(self, actor: Actor, receipt: str) -> list[FoundReceipt]:
        """Exactly this one. The more serious places first."""
        self._policy.read_all(actor)
        return [
            *self._payments(receipt),
            *self._received(receipt),
            *self._refunds(receipt),
            *self._payouts(receipt),
            *self._portal(receipt),
        ]

    def _payments(self, receipt: str) -> list[FoundReceipt]:
        row = PaymentRow
        wanted = select(row).where(
            row.direction == "in",
            or_(row.confirmed_receipt == receipt, row.reported_receipt == receipt),
        )
        return [
            FoundReceipt(
                Whereabouts.PAID_A_BILL,
                one.id,
                receipt,
                one.confirmed_amount or one.amount,
                one.currency,
                one.confirmed_at or one.created_at,
                one.status,
                one.organisation_id,
                one.subject_id,
            )
            for one in self._session.scalars(within(wanted.limit(MOST), row, EVERYONE))
        ]

    def _received(self, receipt: str) -> list[FoundReceipt]:
        row = ReceivedMoneyRow
        return [
            FoundReceipt(
                Whereabouts.CAME_IN,
                one.id,
                receipt,
                one.amount,
                one.currency,
                one.happened_at or one.created_at,
                "listed" if one.listed_at else "only_told",
                None,
                None,
            )
            for one in self._session.scalars(select(row).where(row.receipt == receipt).limit(MOST))
        ]

    def _refunds(self, receipt: str) -> list[FoundReceipt]:
        row, paid = RefundOrderRow, PaymentRow
        statement = (
            select(row, paid.organisation_id, paid.subject_id)
            .outerjoin(paid, paid.id == row.payment_id)
            .where(row.receipt == receipt)
            .limit(MOST)
        )
        return [
            FoundReceipt(
                Whereabouts.GAVE_BACK,
                one.id,
                receipt,
                one.amount,
                one.currency,
                one.ended_at or one.created_at,
                one.standing,
                seller_id,
                bill_id,
            )
            for one, seller_id, bill_id in self._session.execute(within(statement, paid, EVERYONE))
        ]

    def _payouts(self, receipt: str) -> list[FoundReceipt]:
        row = PayoutOrderRow
        wanted = within(select(row).where(row.receipt == receipt).limit(MOST), row, EVERYONE)
        return [
            FoundReceipt(
                Whereabouts.PAID_OUT,
                one.id,
                receipt,
                one.amount,
                one.currency,
                one.ended_at or one.created_at,
                one.standing,
                one.organisation_id,
                None,
            )
            for one in self._session.scalars(wanted)
        ]

    def _portal(self, receipt: str) -> list[FoundReceipt]:
        row = PortalLineRow
        wanted = select(row).where(or_(row.receipt == receipt, row.about_receipt == receipt))
        return [
            FoundReceipt(
                Whereabouts.IN_THE_PORTAL,
                one.id,
                one.receipt,
                one.amount,
                one.currency,
                one.at,
                f"{one.kind}_{'out' if one.is_out else 'in'}",
                None,
                None,
            )
            for one in self._session.scalars(wanted.order_by(row.at, row.id).limit(MOST))
        ]
