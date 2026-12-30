from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.parcels.queries import parcel_labels
from app.features.payments.domain.payment import has_gone_silent
from app.features.payments.domain.refund import RefundStanding, RefundWay
from app.features.payments.policy import PaymentPolicy
from app.features.payments.queries import RefundStep
from app.features.payments.tables import PaymentRow, PayoutNumberRow, PayoutOrderRow, payment_of
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
SHOWN = 2


@dataclass(frozen=True)
class NumberCard:
    id: UUID
    phone_ends_in: str
    registered_name: str = field(repr=False)
    set_at: datetime
    set_by_name: str | None
    usable_from: datetime
    ended_at: datetime | None


@dataclass(frozen=True)
class OwnPayoutNumber:
    """`version` is what a change has to name. `before` has the newest first."""

    version: int
    current: NumberCard | None
    before: list[NumberCard]


@dataclass(frozen=True)
class PayoutCard:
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
    receipt: str | None = field(repr=False)
    created_at: datetime
    ended_at: datetime | None
    steps: list[RefundStep]


@dataclass(frozen=True)
class PayeeCard:
    payout_id: UUID
    phone: str = field(repr=False)
    registered_name: str = field(repr=False)


HISTORY = 50


class PayoutQueries:
    def __init__(self, session: Session, policy: PaymentPolicy, names_of: NamesOf) -> None:
        self._session = session
        self._policy = policy
        self._names_of = names_of

    def own_number(self, actor: Actor, wait: timedelta) -> OwnPayoutNumber:
        """For the seller's administrators. Nobody reads a whole number back, so a stolen session
        learns none."""
        row = PayoutNumberRow
        seller_id = self._policy.read_payout_number(actor)
        statement = within(select(row), row, Scope.organisation(seller_id))
        rows = self._session.scalars(
            statement.order_by(row.version.desc())
            .limit(HISTORY)
            .execution_options(populate_existing=True)
        ).all()
        names = self._names_of(self._session, [one.set_by_id for one in rows if one.set_by_id])
        cards = [
            NumberCard(
                one.id,
                one.phone[-SHOWN:],
                one.registered_name,
                one.created_at,
                names.get(one.set_by_id) if one.set_by_id else None,
                one.created_at + wait,
                one.ended_at,
            )
            for one in rows
        ]
        current = cards[0] if cards and cards[0].ended_at is None else None
        return OwnPayoutNumber(
            rows[0].version if rows else 0, current, cards[1:] if current else cards
        )

    def page(
        self, actor: Actor, paging: PageRequest, now: datetime, *, is_open: bool
    ) -> Page[PayoutCard]:
        self._policy.read_all(actor)
        row = PayoutOrderRow
        wanted = row.ended_at.is_(None) if is_open else row.ended_at.is_not(None)
        page = fetch_page(
            self._session,
            within(select(row).where(wanted), row, EVERYONE),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=is_open,
        )
        orders = page.items
        numbers = self._numbers({one.payout_number_id for one in orders})
        payments = self._payments([one.id for one in orders])
        labels = parcel_labels(self._session, EVERYONE, [one.parcel_id for one in orders])
        people = {person for one in orders for person in (one.asked_by_id, one.decided_by_id)}
        names = self._names_of(self._session, [one for one in people if one])
        cards = [
            PayoutCard(
                id=one.id,
                claim_id=one.claim_id,
                parcel_id=one.parcel_id,
                tracking_number=labels[one.parcel_id].tracking_number
                if one.parcel_id in labels
                else None,
                seller_id=one.organisation_id,
                amount=one.amount,
                currency=one.currency,
                way=RefundWay(one.way),
                standing=RefundStanding(one.standing),
                number_is_newer_than_claim=one.standing == RefundStanding.WAITS_FOR_SECOND.value
                or one.decided_by_id is not None,
                phone_ends_in=numbers[one.payout_number_id].phone[-SHOWN:],
                asked_by_id=one.asked_by_id,
                asked_by_name=names.get(one.asked_by_id) if one.asked_by_id else None,
                decided_by_id=one.decided_by_id,
                decided_by_name=names.get(one.decided_by_id) if one.decided_by_id else None,
                receipt=one.receipt,
                created_at=one.created_at,
                ended_at=one.ended_at,
                steps=_steps(one, payments[one.id], now),
            )
            for one in orders
        ]
        return Page(cards, page.next_cursor)

    def payee_of(self, actor: Actor, order_id: UUID) -> PayeeCard:
        """The whole number, for who sends it by hand."""
        self._policy.pay_out(actor)
        row = PayoutOrderRow
        order = self._session.scalars(
            within(select(row).where(row.id == order_id), row, EVERYONE)
        ).one_or_none()
        if order is None:
            raise NotFound("This was not found.")
        number = self._numbers({order.payout_number_id})[order.payout_number_id]
        return PayeeCard(order.id, number.phone, number.registered_name)

    def _numbers(self, ids: Collection[UUID]) -> Mapping[UUID, PayoutNumberRow]:
        row = PayoutNumberRow
        statement = within(select(row).where(row.id.in_(ids)), row, EVERYONE)
        return {one.id: one for one in self._session.scalars(statement)}

    def _payments(self, ids: Collection[UUID]) -> Mapping[UUID, PaymentRow]:
        statement = within(select(PaymentRow).where(PaymentRow.id.in_(ids)), PaymentRow, EVERYONE)
        return {row.id: row for row in self._session.scalars(statement)}


def _steps(order: PayoutOrderRow, payment: PaymentRow, now: datetime) -> list[RefundStep]:
    if order.standing == RefundStanding.WAITS_FOR_SECOND.value:
        return [RefundStep.APPROVE, RefundStep.DECLINE]
    if order.standing != RefundStanding.DUE.value:
        return []
    if order.way == RefundWay.BY_HAND.value:
        return [RefundStep.RECORD, RefundStep.DECLINE]
    return [RefundStep.RECORD] if has_gone_silent(payment_of(payment), now) else []
