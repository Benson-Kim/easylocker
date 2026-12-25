from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.parcels.queries import parcel_labels, parcels_going_on
from app.features.pay_on_delivery.domain.record import UNSETTLED, CodStatus
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.tables import CodRecordRow, SellerProfileRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within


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
    payee_till: str | None = field(repr=False)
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

    @property
    def id(self) -> UUID:
        """A parcel has one payment at most."""
        return self.parcel_id


@dataclass(frozen=True)
class TillCard:
    """version is 0 while there is none."""

    version: int
    till: str | None = field(repr=False)
    changed_at: datetime | None

    @property
    def pay_on_delivery_available(self) -> bool:
        return self.till is not None


@dataclass(frozen=True)
class PaymentStanding:
    status: CodStatus
    answer_overdue: bool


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
    ) -> Page[PaymentCard]:
        """Oldest booking first. Payments of parcels that have ended wait for nobody."""
        scope, row = self._policy.read(actor), CodRecordRow
        wanted = [status.value for status in statuses or UNSETTLED]
        statement = within(select(row), row, scope).where(
            row.status.in_(wanted), row.parcel_id.in_(parcels_going_on())
        )
        if with_support:
            statement = statement.where(row.with_support_since.is_not(None))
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

    def till(self, actor: Actor) -> TillCard:
        scope = self._policy.read_till(actor)
        row = self._session.scalars(
            within(select(SellerProfileRow), SellerProfileRow, scope).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        return TillCard(row.version, row.default_till, row.updated_at) if row else _NO_TILL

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
                payee_till=row.payee_till,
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
            )
            for row in rows
        ]


_NO_TILL = TillCard(0, None, None)


def payments_of(session: Session, parcel_ids: Collection[UUID]) -> Mapping[UUID, PaymentStanding]:
    """For whoever may already read these parcels, or holds their locks."""
    row = CodRecordRow
    wanted = select(row.parcel_id, row.status, row.recipient_told_at)
    found = session.execute(within(wanted, row, row.parcel_id.in_(parcel_ids)))
    return {
        parcel_id: PaymentStanding(
            CodStatus(status), status == CodStatus.CLAIMED_PAID.value and told_at is not None
        )
        for parcel_id, status, told_at in found
    }


def till_of(session: Session, seller_id: UUID) -> str | None:
    own = Scope.organisation(seller_id)
    found: str | None = session.scalar(
        within(select(SellerProfileRow.default_till), SellerProfileRow, own)
    )
    return found


def has_till(session: Session, seller_id: UUID) -> bool:
    return till_of(session, seller_id) is not None
