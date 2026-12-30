from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.payments.domain.money import Money
from app.features.payments.domain.payout import PayoutNumber, PayoutOrder
from app.features.payments.domain.refund import RefundStanding, RefundWay
from app.features.payments.tables import PayoutNumberRow, PayoutOrderRow
from app.features.settings.queries import PAYMENT_PAYOUT_NUMBER_WAIT_DAYS, SqlSettingValues
from app.shared.scope import Scope
from app.shared.tenancy import SCOPED, within

EVERYONE = Scope.all_organisations()
ENDED_WITHOUT = [RefundStanding.DECLINED.value, RefundStanding.FAILED.value]


class SqlPayoutNumbers:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def current(self, seller_id: UUID) -> PayoutNumber | None:
        row = PayoutNumberRow
        statement = select(row).where(row.organisation_id == seller_id, row.ended_at.is_(None))
        found = self._session.scalars(
            within(statement, row, EVERYONE).execution_options(populate_existing=True)
        ).one_or_none()
        return number_of(found) if found else None

    def lock_current(self, seller_id: UUID) -> PayoutNumber | None:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"payout_number:{seller_id}")))
        )
        return self.current(seller_id)

    def replace(self, fresh: PayoutNumber) -> None:
        row = PayoutNumberRow
        old = update(row).where(row.organisation_id == fresh.seller_id, row.ended_at.is_(None))
        self._session.execute(
            within(old, row, EVERYONE)
            .values(ended_at=self._now, updated_at=self._now)
            .execution_options(synchronize_session=False)
        )
        self._session.execute(
            insert(row)
            .values(
                id=fresh.id,
                organisation_id=fresh.seller_id,
                version=fresh.version,
                phone=fresh.phone,
                registered_name=fresh.registered_name,
                set_by_id=fresh.set_by,
                created_at=fresh.set_at,
                updated_at=self._now,
            )
            .execution_options(**{SCOPED: frozenset({row.__table__})})
        )


class SqlPayoutOrders:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def hold_claim(self, claim_id: UUID) -> None:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"payout_of:{claim_id}")))
        )

    def is_paying(self, claim_id: UUID) -> bool:
        row = PayoutOrderRow
        found = select(row.id).where(row.claim_id == claim_id, row.standing.not_in(ENDED_WITHOUT))
        return self._session.scalar(select(exists(within(found, row, EVERYONE)))) is True

    def add(self, order: PayoutOrder) -> None:
        self._session.execute(
            insert(PayoutOrderRow)
            .values(
                id=order.id,
                organisation_id=order.seller_id,
                claim_id=order.claim_id,
                parcel_id=order.parcel_id,
                payout_number_id=order.number_id,
                amount=order.money.amount,
                currency=order.money.currency,
                way=order.way.value,
                asked_by_id=order.asked_by,
                created_at=order.created_at,
                updated_at=self._now,
                **_how_far(order),
            )
            .execution_options(**{SCOPED: frozenset({PayoutOrderRow.__table__})})
        )

    def save(self, order: PayoutOrder) -> None:
        row = PayoutOrderRow
        self._session.execute(
            within(update(row).where(row.id == order.id), row, EVERYONE)
            .values(**_how_far(order), updated_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def lock(self, order_id: UUID) -> PayoutOrder | None:
        row = PayoutOrderRow
        found = self._session.scalars(
            within(select(row).where(row.id == order_id), row, EVERYONE)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        return order_of(found) if found else None


class PayoutRulesFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def payout_number_wait(self, moment: datetime) -> timedelta:
        return timedelta(days=self._values.value(PAYMENT_PAYOUT_NUMBER_WAIT_DAYS, at=moment))


def number_of(row: PayoutNumberRow) -> PayoutNumber:
    return PayoutNumber(
        row.id,
        row.organisation_id,
        row.version,
        row.phone,
        row.registered_name,
        row.set_by_id,
        row.created_at,
        row.ended_at,
    )


def order_of(row: PayoutOrderRow) -> PayoutOrder:
    return PayoutOrder(
        id=row.id,
        claim_id=row.claim_id,
        parcel_id=row.parcel_id,
        seller_id=row.organisation_id,
        number_id=row.payout_number_id,
        money=Money(row.amount, row.currency),
        way=RefundWay(row.way),
        created_at=row.created_at,
        asked_by=row.asked_by_id,
        standing=RefundStanding(row.standing),
        decided_by=row.decided_by_id,
        decided_at=row.decided_at,
        returned_by=row.returned_by_id,
        receipt=row.receipt,
        ended_at=row.ended_at,
    )


def _how_far(order: PayoutOrder) -> dict[str, Any]:
    return {
        "standing": order.standing.value,
        "decided_by_id": order.decided_by,
        "decided_at": order.decided_at,
        "returned_by_id": order.returned_by,
        "receipt": order.receipt,
        "ended_at": order.ended_at,
    }
