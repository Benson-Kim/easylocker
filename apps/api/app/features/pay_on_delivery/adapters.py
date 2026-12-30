import logging
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, and_, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.parcels.queries import (
    parcels_ended_without_delivery,
    parcels_going_on,
    select_paid_on_delivery,
)
from app.features.parcels.wiring import hold_parcel
from app.features.pay_on_delivery.domain.payee import SellerPayee, payee_from, stored_payee
from app.features.pay_on_delivery.domain.record import (
    AnswerTimes,
    Channel,
    CodRecord,
    CodStatus,
    ConfirmedBy,
    Settlement,
    WaiveReason,
)
from app.features.pay_on_delivery.ports import (
    ClaimRules,
    MoneyToSettle,
    PaidParcel,
    RecipientUpdate,
    SellerQuestion,
    SellerReminder,
    UnrecordedPayment,
)
from app.features.pay_on_delivery.tables import CodRecordRow, SellerProfileRow
from app.features.settings.queries import (
    PAY_ON_DELIVERY_COLLECT_AFTER_ANSWER_HOURS,
    PAY_ON_DELIVERY_GIVE_UP_AFTER_DAYS,
    PAY_ON_DELIVERY_MAX_CLAIMS,
    PAY_ON_DELIVERY_REMIND_SELLER_MINUTES,
    PAY_ON_DELIVERY_SETTLE_AFTER_HOURS,
    PAY_ON_DELIVERY_SUPPORT_AFTER_HOURS,
    PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES,
    SqlSettingValues,
)
from app.shared.errors import StaleVersion
from app.shared.logs import log_event
from app.shared.money import Money
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.uow import UnitOfWork
from app.shared.versioning import update_versioned

logger = logging.getLogger(__name__)
EVERYONE = Scope.all_organisations()


class SqlCodRecords:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_owned(self, scope: Scope, parcel_id: UUID) -> bool:
        found = select(CodRecordRow.id).where(CodRecordRow.parcel_id == parcel_id)
        return self._session.scalar(within(found, CodRecordRow, scope)) is not None

    def find(self, parcel_id: UUID) -> CodRecord | None:
        found = select(CodRecordRow).where(CodRecordRow.parcel_id == parcel_id)
        row = self._session.scalars(within(found, CodRecordRow, EVERYONE)).one_or_none()
        return _to_record(row) if row else None

    def lock(self, scope: Scope, parcel_id: UUID) -> CodRecord | None:
        found = select(CodRecordRow).where(CodRecordRow.parcel_id == parcel_id)
        row = self._session.scalars(
            within(found, CodRecordRow, scope)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        return _to_record(row) if row else None

    def due(self, times: AnswerTimes, now: datetime, limit: int) -> Sequence[UUID]:
        row = CodRecordRow
        waits = [
            (row.seller_reminded_at, times.remind_seller),
            (row.recipient_told_at, times.tell_recipient),
            (row.with_support_since, times.give_to_support),
            (row.wait_ended_at, times.end_wait),
        ]
        statement = (
            select(row.parcel_id)
            .where(
                row.status == CodStatus.CLAIMED_PAID.value,
                or_(
                    *(and_(done.is_(None), row.claimed_at <= now - after) for done, after in waits)
                ),
                row.parcel_id.in_(parcels_going_on()),
            )
            .order_by(row.claimed_at)
            .limit(limit)
        )
        return self._session.scalars(within(statement, row, EVERYONE)).all()

    def to_open(self, limit: int) -> Sequence[UUID]:
        row = CodRecordRow
        said_paid = or_(
            row.status == CodStatus.CONFIRMED.value,
            row.claimed_at.is_not(None),
            row.waive_reason == WaiveReason.PAID_ANOTHER_WAY.value,
        )
        statement = (
            select(row.parcel_id)
            .where(
                row.to_settle_since.is_(None),
                said_paid,
                row.parcel_id.in_(parcels_ended_without_delivery()),
            )
            .limit(limit)
        )
        return self._session.scalars(within(statement, row, EVERYONE)).all()

    def settlements_due(self, times: AnswerTimes, now: datetime, limit: int) -> Sequence[UUID]:
        row = CodRecordRow
        statement = (
            select(row.parcel_id)
            .where(
                row.to_settle_since <= now - times.settlement_to_support,
                row.settlement_with_support_since.is_(None),
                row.settled_at.is_(None),
            )
            .order_by(row.created_at)
            .limit(limit)
        )
        return self._session.scalars(within(statement, row, EVERYONE)).all()

    def add(self, record: CodRecord) -> None:
        till, pochi, name = stored_payee(record.payee)
        self._session.add(
            CodRecordRow(
                id=record.id,
                organisation_id=record.seller_id,
                parcel_id=record.parcel_id,
                expected=record.expected.amount,
                currency=record.expected.currency,
                payee_till=till,
                payee_pochi=pochi,
                payee_name=name,
                version=record.version,
                created_at=record.created_at,
                **_changing(record),
            )
        )
        self._session.flush()

    def save(self, record: CodRecord, expected_version: int) -> None:
        update_versioned(
            self._session,
            CodRecordRow,
            record.id,
            reach=Scope.organisation(record.seller_id),
            expected_version=expected_version,
            new_version=record.version,
            values=_changing(record),
        )

    def save_steps(self, record: CodRecord) -> None:
        steps = {
            "seller_reminded_at": record.seller_reminded_at,
            "recipient_told_at": record.recipient_told_at,
            "with_support_since": record.with_support_since,
            "wait_ended_at": record.wait_ended_at,
            "to_settle_since": record.to_settle_since,
            "settlement_with_support_since": record.settlement_with_support_since,
            **_asking(record),
        }
        self._session.execute(
            within(update(CodRecordRow), CodRecordRow, CodRecordRow.id == record.id)
            .values(**steps)
            .execution_options(synchronize_session=False)
        )

    def missing(self, booked_since: datetime, limit: int) -> Sequence[UnrecordedPayment]:
        def is_recorded(parcel_id: ColumnElement[UUID]) -> ColumnElement[bool]:
            same = select(CodRecordRow.id).where(CodRecordRow.parcel_id == parcel_id)
            return within(same, CodRecordRow, EVERYONE).exists()

        found = select_paid_on_delivery(booked_since, unless=is_recorded).limit(limit)
        return [
            UnrecordedPayment(parcel_id, seller_id, Money(amount, currency))
            for parcel_id, seller_id, amount, currency in self._session.execute(found)
        ]


def _asking(record: CodRecord) -> dict[str, Any]:
    channel = record.seller_asked_by
    return {
        "seller_asked_at": record.seller_asked_at,
        "seller_asked_by": channel.value if channel else None,
        "seller_ask_failed_at": record.seller_ask_failed_at,
    }


def _changing(record: CodRecord) -> dict[str, Any]:
    kind, reason = record.confirmed_by_kind, record.waive_reason
    return {
        "status": record.status.value,
        "claimed_at": record.claimed_at,
        "claim_event_id": record.claim_event_id,
        "seller_reminded_at": record.seller_reminded_at,
        "recipient_told_at": record.recipient_told_at,
        "with_support_since": record.with_support_since,
        "confirmed_at": record.confirmed_at,
        "confirmed_by_kind": kind.value if kind else None,
        "confirmed_by_id": record.confirmed_by,
        "disputed_at": record.disputed_at,
        "disputed_by_id": record.disputed_by,
        "waived_at": record.waived_at,
        "waived_by_id": record.waived_by,
        "waive_reason": reason.value if reason else None,
        "waive_note": record.waive_note,
        "claims": record.claims,
        "claim_made_at": record.claim_made_at,
        **_asking(record),
        "wait_ended_at": record.wait_ended_at,
        "to_settle_since": record.to_settle_since,
        "settlement_with_support_since": record.settlement_with_support_since,
        "repaid_at": record.repaid_at,
        "repaid_by_id": record.repaid_by,
        "settled_at": record.settled_at,
        "settled_by_id": record.settled_by,
        "settlement": record.settlement.value if record.settlement else None,
        "settlement_note": record.settlement_note,
        "updated_at": record.updated_at,
    }


def _to_record(row: CodRecordRow) -> CodRecord:
    return CodRecord(
        id=row.id,
        parcel_id=row.parcel_id,
        seller_id=row.organisation_id,
        expected=Money(row.expected, row.currency),
        payee=payee_from(row.payee_till, row.payee_pochi, row.payee_name),
        status=CodStatus(row.status),
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
        claimed_at=row.claimed_at,
        claim_event_id=row.claim_event_id,
        seller_reminded_at=row.seller_reminded_at,
        recipient_told_at=row.recipient_told_at,
        with_support_since=row.with_support_since,
        confirmed_at=row.confirmed_at,
        confirmed_by_kind=ConfirmedBy(row.confirmed_by_kind) if row.confirmed_by_kind else None,
        confirmed_by=row.confirmed_by_id,
        disputed_at=row.disputed_at,
        disputed_by=row.disputed_by_id,
        waived_at=row.waived_at,
        waived_by=row.waived_by_id,
        waive_reason=WaiveReason(row.waive_reason) if row.waive_reason else None,
        waive_note=row.waive_note,
        claims=row.claims,
        claim_made_at=row.claim_made_at,
        seller_asked_at=row.seller_asked_at,
        seller_asked_by=Channel(row.seller_asked_by) if row.seller_asked_by else None,
        seller_ask_failed_at=row.seller_ask_failed_at,
        wait_ended_at=row.wait_ended_at,
        to_settle_since=row.to_settle_since,
        settlement_with_support_since=row.settlement_with_support_since,
        repaid_at=row.repaid_at,
        repaid_by=row.repaid_by_id,
        settled_at=row.settled_at,
        settled_by=row.settled_by_id,
        settlement=Settlement(row.settlement) if row.settlement else None,
        settlement_note=row.settlement_note,
    )


class SqlPayees:
    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, seller_id: UUID) -> SellerPayee | None:
        own = within(select(SellerProfileRow), SellerProfileRow, Scope.organisation(seller_id))
        row = self._session.scalars(
            own.with_for_update().execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        payee = payee_from(row.default_till, row.pochi_number, row.payee_name)
        if payee is None:
            return None
        return SellerPayee(
            row.id,
            row.organisation_id,
            payee,
            row.version,
            row.created_at,
            row.updated_at,
        )

    def add(self, chosen: SellerPayee) -> None:
        till, pochi, name = stored_payee(chosen.payee)
        row = SellerProfileRow(
            id=chosen.id,
            organisation_id=chosen.seller_id,
            default_till=till,
            pochi_number=pochi,
            payee_name=name,
            version=chosen.version,
            created_at=chosen.created_at,
            updated_at=chosen.updated_at,
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise StaleVersion from None

    def save(self, chosen: SellerPayee, expected_version: int) -> None:
        till, pochi, name = stored_payee(chosen.payee)
        update_versioned(
            self._session,
            SellerProfileRow,
            chosen.id,
            reach=Scope.organisation(chosen.seller_id),
            expected_version=expected_version,
            new_version=chosen.version,
            values={
                "default_till": till,
                "pochi_number": pochi,
                "payee_name": name,
                "updated_at": chosen.updated_at,
            },
        )


class LockedParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def lock(self, parcel_id: UUID) -> PaidParcel | None:
        return hold_parcel(self._uow, parcel_id)


class TimesFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, moment: datetime) -> AnswerTimes:
        value = self._values.value
        to_support = timedelta(hours=value(PAY_ON_DELIVERY_SUPPORT_AFTER_HOURS, moment))
        tries = timedelta(days=value(PAY_ON_DELIVERY_GIVE_UP_AFTER_DAYS, moment))
        return AnswerTimes(
            remind_seller=timedelta(minutes=value(PAY_ON_DELIVERY_REMIND_SELLER_MINUTES, moment)),
            tell_recipient=timedelta(minutes=value(PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES, moment)),
            give_to_support=to_support,
            end_wait=to_support + tries,
            settlement_to_support=timedelta(
                hours=value(PAY_ON_DELIVERY_SETTLE_AFTER_HOURS, moment)
            ),
        )

    def rules_at(self, moment: datetime) -> ClaimRules:
        value = self._values.value
        return ClaimRules(
            max_claims=value(PAY_ON_DELIVERY_MAX_CLAIMS, moment),
            collect_after_answer=timedelta(
                hours=value(PAY_ON_DELIVERY_COLLECT_AFTER_ANSWER_HOURS, moment)
            ),
        )


class LoggedPaymentNotices:
    """For development. The log says who would have been told, by id, and never a phone, a till
    or an amount. No provider took anything, so nobody was told."""

    def ask_seller(
        self, notice: SellerQuestion, *, message_id: UUID, timeout: timedelta
    ) -> Channel | None:
        log_event(
            logger,
            logging.INFO,
            "payment_notice.seller_asked",
            message_id=str(message_id),
            parcel_id=str(notice.parcel_id),
        )
        return None

    def remind_seller(
        self, notice: SellerReminder, *, message_id: UUID, timeout: timedelta
    ) -> Channel | None:
        log_event(
            logger,
            logging.INFO,
            "payment_notice.seller_reminded",
            message_id=str(message_id),
            seller_id=str(notice.seller_id),
            parcel_id=str(notice.parcel_id),
        )
        return None

    def update_recipient(
        self, notice: RecipientUpdate, *, message_id: UUID, timeout: timedelta
    ) -> None:
        log_event(
            logger,
            logging.INFO,
            "payment_notice.recipient_updated",
            message_id=str(message_id),
            parcel_id=str(notice.parcel_id),
            status=notice.status.value,
        )

    def tell_seller_to_settle(
        self, notice: MoneyToSettle, *, message_id: UUID, timeout: timedelta
    ) -> None:
        log_event(
            logger,
            logging.INFO,
            "payment_notice.seller_told_to_settle",
            message_id=str(message_id),
            seller_id=str(notice.seller_id),
            parcel_id=str(notice.parcel_id),
        )

    def tell_recipient_of_settlement(
        self, notice: MoneyToSettle, *, message_id: UUID, timeout: timedelta
    ) -> None:
        log_event(
            logger,
            logging.INFO,
            "payment_notice.recipient_told_of_settlement",
            message_id=str(message_id),
            parcel_id=str(notice.parcel_id),
            said_repaid=notice.said_repaid,
        )
