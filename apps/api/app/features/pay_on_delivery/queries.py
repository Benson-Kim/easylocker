from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Row, and_, or_, select
from sqlalchemy.orm import Session

from app.features.parcels.queries import parcel_labels, parcels_going_on, sealed_goods_of
from app.features.pay_on_delivery.domain.payee import Payee, payee_from
from app.features.pay_on_delivery.domain.record import UNSETTLED, CodStatus, WaiveReason
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.tables import CodRecordRow, SellerProfileRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERY_RECORD = Scope.all_organisations()


@dataclass(frozen=True)
class PaymentCard:
    parcel_id: UUID
    seller_id: UUID
    version: int
    status: str
    tracking_number: str
    parcel_status: str
    recipient_name: str = field(repr=False)
    pickup_deadline: datetime | None
    amount: Decimal
    currency: str
    payee: Payee | None = field(repr=False)
    created_at: datetime
    claimed_at: datetime | None
    recipient_told_at: datetime | None
    with_support_since: datetime | None
    confirmed_at: datetime | None
    confirmed_by_kind: str | None
    confirmed_by: UUID | None
    disputed_at: datetime | None
    disputed_by: UUID | None
    waived_at: datetime | None
    waived_by: UUID | None
    waive_reason: str | None
    waive_note: str | None = field(repr=False)
    claims: int
    claim_made_at: datetime | None
    seller_asked_at: datetime | None
    seller_asked_by: str | None
    seller_ask_failed_at: datetime | None
    wait_ended_at: datetime | None
    to_settle_since: datetime | None
    settlement_with_support_since: datetime | None
    repaid_at: datetime | None
    repaid_by: UUID | None
    settled_at: datetime | None
    settled_by: UUID | None
    settlement: str | None
    settlement_note: str | None = field(repr=False)

    @property
    def payee_till(self) -> str | None:
        return self.payee.public_number if self.payee else None

    @property
    def id(self) -> UUID:
        """A parcel has one payment at most."""
        return self.parcel_id


@dataclass(frozen=True)
class PayeeCard:
    """version is 0 while there is none."""

    version: int
    payee: Payee | None = field(repr=False)
    changed_at: datetime | None

    @property
    def pay_on_delivery_available(self) -> bool:
        return self.payee is not None

    @property
    def till(self) -> str | None:
        return self.payee.public_number if self.payee else None


@dataclass(frozen=True)
class PaymentStanding:
    """waits_for_answer ends with the seller's answer, or when nobody could reach the seller.
    said_paid_at is there while the recipient's word has no answer."""

    status: CodStatus
    waits_for_answer: bool
    answer_overdue: bool
    was_received: bool
    claimed_before: bool
    said_paid_at: datetime | None = None


class PayOnDeliveryQueries:
    def __init__(self, session: Session, policy: PayOnDeliveryPolicy) -> None:
        self._session = session
        self._policy = policy

    def page(
        self,
        actor: Actor,
        statuses: Collection[CodStatus],
        request: PageRequest,
        *,
        with_support: bool = False,
        to_settle: bool | None = None,
    ) -> Page[PaymentCard]:
        """Oldest booking first. A payment waits for somebody while its parcel is on its way, and
        after the parcel ended without a delivery until it is settled."""
        scope, row = self._policy.read(actor), CodRecordRow
        settling = and_(row.to_settle_since.is_not(None), row.settled_at.is_(None))
        going_on = and_(
            row.status.in_([status.value for status in statuses or UNSETTLED]),
            row.parcel_id.in_(parcels_going_on()),
        )
        if statuses:
            settling = and_(settling, row.status.in_([status.value for status in statuses]))
        if with_support:
            settling = and_(settling, row.settlement_with_support_since.is_not(None))
            going_on = and_(going_on, row.with_support_since.is_not(None))
        kinds = {True: settling, False: going_on, None: or_(going_on, settling)}
        statement = within(select(row), row, scope).where(kinds[to_settle])
        found = fetch_page(
            self._session,
            statement,
            request,
            created_at=row.created_at,
            row_id=row.id,
            oldest_first=True,
        )
        return Page(self._cards(found.items, scope), found.next_cursor)

    def one(self, actor: Actor, parcel_id: UUID) -> PaymentCard:
        scope = self._policy.read(actor)
        found = select(CodRecordRow).where(CodRecordRow.parcel_id == parcel_id)
        row = self._session.scalars(
            within(found, CodRecordRow, scope).execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("No payment is expected for this parcel.")
        return self._cards([row], scope)[0]

    def payee(self, actor: Actor) -> PayeeCard:
        scope = self._policy.read_till(actor)
        row = self._session.scalars(
            within(select(SellerProfileRow), SellerProfileRow, scope).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        if row is None:
            return PayeeCard(0, None, None)
        return PayeeCard(row.version, _payee_of(row), row.updated_at)

    def _cards(self, rows: Collection[CodRecordRow], scope: Scope) -> list[PaymentCard]:
        labels = parcel_labels(self._session, scope, [row.parcel_id for row in rows])
        return [
            PaymentCard(
                parcel_id=row.parcel_id,
                seller_id=row.organisation_id,
                version=row.version,
                status=row.status,
                tracking_number=labels[row.parcel_id].tracking_number,
                parcel_status=labels[row.parcel_id].status,
                recipient_name=labels[row.parcel_id].recipient_name,
                pickup_deadline=labels[row.parcel_id].pickup_deadline,
                amount=row.expected,
                currency=row.currency,
                payee=payee_from(row.payee_till, row.payee_pochi, row.payee_name),
                created_at=row.created_at,
                claimed_at=row.claimed_at,
                recipient_told_at=row.recipient_told_at,
                with_support_since=row.with_support_since,
                confirmed_at=row.confirmed_at,
                confirmed_by_kind=row.confirmed_by_kind,
                confirmed_by=row.confirmed_by_id,
                disputed_at=row.disputed_at,
                disputed_by=row.disputed_by_id,
                waived_at=row.waived_at,
                waived_by=row.waived_by_id,
                waive_reason=row.waive_reason,
                waive_note=row.waive_note,
                claims=row.claims,
                claim_made_at=row.claim_made_at,
                seller_asked_at=row.seller_asked_at,
                seller_asked_by=row.seller_asked_by,
                seller_ask_failed_at=row.seller_ask_failed_at,
                wait_ended_at=row.wait_ended_at,
                to_settle_since=row.to_settle_since,
                settlement_with_support_since=row.settlement_with_support_since,
                repaid_at=row.repaid_at,
                repaid_by=row.repaid_by_id,
                settled_at=row.settled_at,
                settled_by=row.settled_by_id,
                settlement=row.settlement,
                settlement_note=row.settlement_note,
            )
            for row in rows
        ]


def payments_of(session: Session, parcel_ids: Collection[UUID]) -> Mapping[UUID, PaymentStanding]:
    """For whoever may already read these parcels, or holds their locks."""
    row = CodRecordRow
    wanted = select(
        row.parcel_id,
        row.status,
        row.claimed_at,
        row.recipient_told_at,
        row.wait_ended_at,
        row.waive_reason,
    )
    found = session.execute(within(wanted, row, row.parcel_id.in_(parcel_ids)))
    return {item.parcel_id: _standing(item) for item in found}


def _standing(item: Row[Any]) -> PaymentStanding:
    elsewhere = item.waive_reason == WaiveReason.PAID_ANOTHER_WAY.value
    waits = item.status == CodStatus.CLAIMED_PAID.value and item.wait_ended_at is None
    return PaymentStanding(
        CodStatus(item.status),
        waits_for_answer=waits,
        answer_overdue=waits and item.recipient_told_at is not None,
        was_received=item.status == CodStatus.CONFIRMED.value or elsewhere,
        claimed_before=item.claimed_at is not None,
        said_paid_at=_said_paid_at(item.status, item.claimed_at),
    )


def _said_paid_at(status: str, claimed_at: datetime | None) -> datetime | None:
    return claimed_at if status == CodStatus.CLAIMED_PAID.value else None


@dataclass(frozen=True)
class CounterCard:
    parcel_id: UUID
    status: str
    amount: Decimal
    currency: str
    payee: Payee | None = field(repr=False)
    said_paid_at: datetime | None
    sealed_goods: str | None


@dataclass(frozen=True)
class RecipientsPayment:
    """answered_at is of the answer that stands now. The three about money that has to come back
    are of a parcel that ended without a delivery."""

    status: CodStatus
    amount: Decimal
    currency: str
    payee: Payee | None = field(repr=False)
    claims: int
    claimed_at: datetime | None
    seller_asked_at: datetime | None
    seller_reminded_at: datetime | None
    wait_ended_at: datetime | None
    answered_at: datetime | None
    to_settle_since: datetime | None
    repaid_at: datetime | None
    settled_at: datetime | None


def payment_of_recipient(session: Session, parcel_id: UUID) -> RecipientsPayment | None:
    """The caller has let this recipient in, and decides when they may see where to pay."""
    wanted = select(CodRecordRow).where(CodRecordRow.parcel_id == parcel_id)
    row = session.scalars(within(wanted, CodRecordRow, EVERY_RECORD)).one_or_none()
    if row is None:
        return None
    answered = {
        CodStatus.CONFIRMED.value: row.confirmed_at,
        CodStatus.DISPUTED.value: row.disputed_at,
        CodStatus.WAIVED.value: row.waived_at,
    }
    return RecipientsPayment(
        status=CodStatus(row.status),
        amount=row.expected,
        currency=row.currency,
        payee=payee_from(row.payee_till, row.payee_pochi, row.payee_name),
        claims=row.claims,
        claimed_at=row.claimed_at,
        seller_asked_at=row.seller_asked_at,
        seller_reminded_at=row.seller_reminded_at,
        wait_ended_at=row.wait_ended_at,
        answered_at=answered.get(row.status),
        to_settle_since=row.to_settle_since,
        repaid_at=row.repaid_at,
        settled_at=row.settled_at,
    )


TO_BE_PAID = frozenset({CodStatus.EXPECTED.value, CodStatus.DISPUTED.value})


def counter_card(session: Session, parcel_id: UUID) -> CounterCard:
    """For whoever holds the parcel. The payee is left out once somebody said that it was paid, so
    that nobody pays twice."""
    wanted = select(CodRecordRow).where(CodRecordRow.parcel_id == parcel_id)
    row = session.scalars(within(wanted, CodRecordRow, EVERY_RECORD)).one_or_none()
    if row is None:
        raise NotFound("No payment is expected here for this parcel.")
    payee = payee_from(row.payee_till, row.payee_pochi, row.payee_name)
    unpaid = row.status in TO_BE_PAID
    return CounterCard(
        parcel_id,
        row.status,
        row.expected,
        row.currency,
        payee if unpaid else None,
        _said_paid_at(row.status, row.claimed_at),
        sealed_goods_of(session, [parcel_id]).get(parcel_id),
    )


def _payee_of(row: SellerProfileRow) -> Payee | None:
    return payee_from(row.default_till, row.pochi_number, row.payee_name)


def payee_of(session: Session, seller_id: UUID) -> Payee | None:
    own = Scope.organisation(seller_id)
    row = session.scalar(within(select(SellerProfileRow), SellerProfileRow, own))
    return _payee_of(row) if row else None


def has_payee(session: Session, seller_id: UUID) -> bool:
    return payee_of(session, seller_id) is not None
