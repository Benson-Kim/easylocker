from collections.abc import Collection, Mapping, Sequence
from datetime import datetime, timedelta
from decimal import Decimal
from functools import partial
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, and_, case, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.parcels.queries import unpaid_fees, waits_to_leave
from app.features.payments.domain.bill import (
    BillLine,
    BillPart,
    BillStatus,
    FeeBill,
    TakenAs,
)
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import (
    Payment,
)
from app.features.payments.domain.provider import ProviderEvent, Verdict
from app.features.payments.domain.query_budget import QueryBudget
from app.features.payments.domain.reference import read_reference
from app.features.payments.domain.refund import RefundOrder, RefundStanding
from app.features.payments.domain.terms import (
    PaymentSubject,
    SubjectKind,
)
from app.features.payments.ports import (
    CarriageTerms,
    DueFee,
    Listed,
    PaymentTimes,
    Received,
    Sweep,
    Transfer,
)
from app.features.payments.tables import (
    FeeBillLineRow,
    FeeBillPartRow,
    FeeBillRow,
    FinanceCaseRow,
    PaymentEventRow,
    PaymentQueryRow,
    PaymentRow,
    PayoutOrderRow,
    ProviderSweepRow,
    ReceivedMoneyRow,
    RefundOrderRow,
    money_of,
    order_of,
    payment_of,
    refunds_of,
    state_values,
    terms_values,
)
from app.features.settings.queries import (
    PAYMENT_CALLBACK_WAIT_SECONDS,
    PAYMENT_REFUND_ALONE_IN_A_DAY,
    PAYMENT_REFUND_ALONE_UP_TO,
    PAYMENT_UNKNOWN_DEADLINE_HOURS,
    SqlSettingValues,
)
from app.shared.scope import Scope
from app.shared.tenancy import SCOPED, within
from app.shared.versioning import update_versioned

EVERYONE = Scope.all_organisations()
WHOLE_ROW = {"populate_existing": True}
WRITTEN_AT_ONCE = 500
SWEPT_EVERY = timedelta(minutes=10)
SWEPT_AT_FIRST = timedelta(hours=47)
"""As far back as M-Pesa's list reaches."""
SEEN_TWICE = timedelta(hours=3)
"""What was swept before is read again, because a payment can enter the list late."""
ALL_OF_IT_EVERY = timedelta(hours=6)
"""The list is read as far back as it goes, for what entered it very late. When that fails, the
short readings go on."""
SETTLED_WITHIN = timedelta(days=1)
"""How long finance has for a case before it is late."""

QUERIES = QueryBudget(
    max_per_payment=30,
    first_wait=timedelta(seconds=10),
    longest_wait=timedelta(hours=1),
    max_per_provider=60,
    provider_window=timedelta(minutes=1),
)
"""The first answers come within a minute, when somebody waits at the page. Thirty of them reach
beyond a day, which is longer than any payment may stay unknown."""


def _insert(session: Session, table: Any, **values: Any) -> None:
    session.execute(
        insert(table).values(**values).execution_options(**{SCOPED: frozenset({table.__table__})})
    )


class SqlPayments:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now
        self._loaded: dict[UUID, tuple[int, frozenset[UUID]]] = {}

    def add(self, payment: Payment, seller_id: UUID, *, returns_held_money: bool = False) -> None:
        self._session.add(
            PaymentRow(
                id=payment.id,
                organisation_id=seller_id,
                version=1,
                created_at=payment.created_at,
                updated_at=self._now,
                returns_held_money=returns_held_money,
                **terms_values(payment.terms),
                **state_values(payment),
            )
        )
        self._session.flush()
        self._loaded[payment.id] = (1, frozenset())

    def save(self, payment: Payment) -> None:
        version, asked = self._loaded[payment.id]
        update_versioned(
            self._session,
            PaymentRow,
            payment.id,
            expected_version=version,
            new_version=version + 1,
            values={**state_values(payment), "updated_at": self._now},
            reach=EVERYONE,
        )
        for query_id in payment.open_query_ids - asked:
            _insert(
                self._session,
                PaymentQueryRow,
                id=query_id,
                payment_id=payment.id,
                provider=payment.terms.provider,
                created_at=self._now,
                updated_at=self._now,
            )
        answered = asked - payment.open_query_ids
        if answered:
            self._session.execute(
                update(PaymentQueryRow)
                .where(PaymentQueryRow.id.in_(answered))
                .values(answered_at=self._now, updated_at=self._now)
            )
        self._loaded[payment.id] = (version + 1, payment.open_query_ids)

    def subject_of(self, payment_id: UUID) -> PaymentSubject | None:
        row = PaymentRow
        found = self._session.execute(
            within(
                select(row.subject_kind, row.subject_id).where(row.id == payment_id), row, EVERYONE
            )
        ).one_or_none()
        return PaymentSubject(SubjectKind(found[0]), found[1]) if found else None

    def with_prompt(self, provider: str, reference: str) -> UUID | None:
        return self._id_where(
            PaymentRow.provider == provider, PaymentRow.prompt_reference == reference
        )

    def with_key(self, idempotency_key: str) -> UUID | None:
        return self._id_where(PaymentRow.idempotency_key == idempotency_key)

    def _id_where(self, *conditions: Any) -> UUID | None:
        statement = within(select(PaymentRow.id).where(*conditions), PaymentRow, EVERYONE)
        return self._session.scalars(statement).one_or_none()

    def lock(self, payment_id: UUID) -> Payment | None:
        return next(iter(self._locked(PaymentRow.id == payment_id)), None)

    def of(self, subject: PaymentSubject) -> Sequence[Payment]:
        return self._locked(
            PaymentRow.subject_kind == subject.kind.value, PaymentRow.subject_id == subject.id
        )

    def _locked(self, *conditions: Any) -> list[Payment]:
        statement = (
            within(select(PaymentRow).where(*conditions), PaymentRow, EVERYONE)
            .order_by(PaymentRow.created_at, PaymentRow.id)
            .with_for_update()
            .execution_options(**WHOLE_ROW)
        )
        rows = self._session.scalars(statement).all()
        refunds = refunds_of(self._session, [row.id for row in rows])
        return [self._payment(row, refunds.get(row.id, ())) for row in rows]

    def _payment(self, row: PaymentRow, refunds: Sequence[PaymentRow]) -> Payment:
        queries = select(PaymentQueryRow.id).where(
            PaymentQueryRow.payment_id == row.id, PaymentQueryRow.answered_at.is_(None)
        )
        heard = select(PaymentEventRow.provider_event_id).where(
            PaymentEventRow.payment_id == row.id
        )
        asked = frozenset(self._session.scalars(queries))
        self._loaded[row.id] = (row.version, asked)
        return payment_of(row, asked, frozenset(self._session.scalars(heard)), refunds)

    def store_event(self, payment_id: UUID | None, event: ProviderEvent, typed: str | None) -> None:
        self._session.execute(
            insert(PaymentEventRow)
            .values(
                id=uuid4(),
                payment_id=payment_id,
                provider=event.provider,
                provider_event_id=event.event_id,
                prompt_reference=event.prompt_reference,
                verdict=event.verdict.value,
                amount=event.amount.amount if event.amount else None,
                currency=event.amount.currency if event.amount else None,
                receipt=event.receipt,
                typed_account=typed,
                created_at=event.received_at,
            )
            .on_conflict_do_nothing()
        )

    def unmatched(self, provider: str, prompt_reference: str) -> Sequence[ProviderEvent]:
        row = PaymentEventRow
        statement = (
            select(row)
            .where(
                row.provider == provider,
                row.prompt_reference == prompt_reference,
                row.payment_id.is_(None),
            )
            .order_by(row.created_at, row.id)
        )
        return [
            ProviderEvent(
                found.provider,
                found.prompt_reference,
                Verdict(found.verdict),
                found.created_at,
                money_of(found.amount, found.currency),
                found.receipt,
            )
            for found in self._session.scalars(statement)
        ]

    def recent_queries(self, provider: str, since: datetime) -> Sequence[datetime]:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"payment_query:{provider}")))
        )
        row = PaymentQueryRow
        return self._session.scalars(
            select(row.created_at).where(row.provider == provider, row.created_at > since)
        ).all()


class SqlBills:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def hold_seller(self, seller_id: UUID) -> None:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"fee_bill:{seller_id}")))
        )

    def add(self, bill: FeeBill) -> bool:
        written = {"created_at": bill.created_at, "updated_at": self._now}
        added = self._session.execute(
            insert(FeeBillRow)
            .values(
                id=bill.id,
                seller_organisation_id=bill.seller_id,
                reference=bill.reference,
                amount=bill.total.amount,
                currency=bill.total.currency,
                asked_by_id=bill.asked_by,
                **_how_it_stands(bill),
                **written,
            )
            .on_conflict_do_nothing(index_elements=["reference"])
            .returning(FeeBillRow.id)
            .execution_options(**{SCOPED: frozenset({FeeBillRow.__table__})})
        ).first()
        if added is None:
            return False
        for line in bill.lines:
            line_id = uuid4()
            _insert(
                self._session,
                FeeBillLineRow,
                id=line_id,
                seller_organisation_id=bill.seller_id,
                fee_bill_id=bill.id,
                parcel_id=line.parcel_id,
                amount=line.money.amount,
                is_held=True,
                **written,
            )
            for place, part in enumerate(line.parts):
                _insert(
                    self._session,
                    FeeBillPartRow,
                    id=uuid4(),
                    fee_bill_line_id=line_id,
                    place=place,
                    label=part.label,
                    amount=part.money.amount,
                    payee_organisation_id=part.payee_id,
                    taken_as=part.taken_as.value,
                    created_at=bill.created_at,
                )
        return True

    def save(self, bill: FeeBill) -> None:
        bills, lines = FeeBillRow, FeeBillLineRow
        self._session.execute(
            within(update(bills).where(bills.id == bill.id), bills, EVERYONE)
            .values(**_how_it_stands(bill), updated_at=self._now)
            .execution_options(synchronize_session=False)
        )
        self._session.execute(
            within(update(lines).where(lines.fee_bill_id == bill.id), lines, EVERYONE)
            .values(is_held=bill.status is not BillStatus.CLOSED, updated_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def lock(self, bill_id: UUID, scope: Scope) -> FeeBill | None:
        return next(iter(self._locked(scope, FeeBillRow.id == bill_id)), None)

    def with_reference(self, reference: str) -> UUID | None:
        statement = select(FeeBillRow.id).where(FeeBillRow.reference == reference)
        return self._session.scalars(within(statement, FeeBillRow, EVERYONE)).one_or_none()

    def open_with(self, parcel_ids: Collection[UUID]) -> Sequence[FeeBill]:
        lines = FeeBillLineRow
        holding = within(
            select(lines.fee_bill_id).where(lines.parcel_id.in_(parcel_ids), lines.is_held),
            lines,
            EVERYONE,
        )
        return self._locked(
            EVERYONE, FeeBillRow.id.in_(holding), FeeBillRow.status == BillStatus.OPEN.value
        )

    def paid_with(self, parcel_id: UUID) -> UUID | None:
        line, bill = FeeBillLineRow, FeeBillRow
        statement = (
            select(bill.id)
            .join(line, line.fee_bill_id == bill.id)
            .where(line.parcel_id == parcel_id, bill.status == BillStatus.PAID.value)
        )
        scoped = within(within(statement, line, EVERYONE), bill, EVERYONE)
        return self._session.scalars(scoped).one_or_none()

    def are_free(self, bill: FeeBill) -> bool:
        lines = FeeBillLineRow
        held = within(
            select(lines.id).where(
                lines.parcel_id.in_(bill.parcel_ids), lines.is_held, lines.fee_bill_id != bill.id
            ),
            lines,
            EVERYONE,
        )
        return not self._session.scalar(select(exists(held)))

    def _locked(self, scope: Scope, *conditions: Any) -> list[FeeBill]:
        statement = (
            within(select(FeeBillRow).where(*conditions), FeeBillRow, scope)
            .order_by(FeeBillRow.id)
            .with_for_update()
            .execution_options(**WHOLE_ROW)
        )
        rows = self._session.scalars(statement).all()
        lines = self._lines_of([row.id for row in rows])
        parts = self._parts_of([line.id for found in lines.values() for line in found])
        return [_bill(row, lines[row.id], parts) for row in rows]

    def _lines_of(self, bill_ids: Collection[UUID]) -> Mapping[UUID, list[FeeBillLineRow]]:
        row = FeeBillLineRow
        found: dict[UUID, list[FeeBillLineRow]] = {bill_id: [] for bill_id in bill_ids}
        statement = within(select(row).where(row.fee_bill_id.in_(bill_ids)), row, EVERYONE)
        for line in self._session.scalars(statement.order_by(row.created_at, row.id)):
            found[line.fee_bill_id].append(line)
        return found

    def _parts_of(self, line_ids: Collection[UUID]) -> Mapping[UUID, list[FeeBillPartRow]]:
        row = FeeBillPartRow
        found: dict[UUID, list[FeeBillPartRow]] = {line_id: [] for line_id in line_ids}
        statement = select(row).where(row.fee_bill_line_id.in_(line_ids)).order_by(row.place)
        for part in self._session.scalars(statement):
            found[part.fee_bill_line_id].append(part)
        return found


class FeesOfParcels:
    """What the parcels say is due. Whoever changes the amount that a seller pays changes it
    there."""

    def __init__(self, session: Session, terms: CarriageTerms, now: datetime) -> None:
        self._session = session
        self._terms = terms
        self._now = now

    def among(self, seller_id: UUID, parcel_ids: Collection[UUID]) -> Sequence[DueFee]:
        return [
            DueFee(
                due.parcel_id,
                Money(due.amount, due.currency),
                tuple(self._part(part, due.currency) for part in due.parts),
            )
            for due in unpaid_fees(self._session, seller_id, parcel_ids)
        ]

    def _part(self, part: Mapping[str, Any], currency: str) -> BillPart:
        label, payee_id = part["label"], UUID(part["payee_organisation_id"])
        return BillPart(
            label,
            Money(Decimal(part["amount"]), currency),
            payee_id,
            self._terms.taken_as(payee_id, label, self._now),
        )


class SqlCases:
    def __init__(self, session: Session) -> None:
        self._session = session

    def open(self, payment_id: UUID, reason: FinanceCaseReason, now: datetime) -> None:
        self._session.execute(
            insert(FinanceCaseRow)
            .values(
                id=uuid4(),
                payment_id=payment_id,
                reason=reason.value,
                due_at=now + SETTLED_WITHIN,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing()
        )

    def payment_of(self, case_id: UUID) -> UUID | None:
        row = FinanceCaseRow
        wanted = select(row.payment_id).where(row.id == case_id, row.closed_at.is_(None))
        return self._session.scalars(wanted).one_or_none()

    def close(
        self, payment_id: UUID, reasons: Collection[FinanceCaseReason], now: datetime
    ) -> None:
        row = FinanceCaseRow
        self._session.execute(
            update(row)
            .where(
                row.payment_id == payment_id,
                row.reason.in_([reason.value for reason in reasons]),
                row.closed_at.is_(None),
            )
            .values(closed_at=now, updated_at=now)
            .execution_options(synchronize_session=False)
        )


class SqlReceivedMoney:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def reported(self, transfer: Transfer) -> None:
        self._session.execute(
            insert(ReceivedMoneyRow)
            .values(
                self._values(transfer.provider, transfer.receipt, transfer.money, transfer.typed)
            )
            .on_conflict_do_nothing()
        )

    def placed(self, provider: str, receipt: str, payment_id: UUID) -> None:
        row = ReceivedMoneyRow
        self._session.execute(
            update(row)
            .where(row.provider == provider, row.receipt == receipt, row.payment_id.is_(None))
            .values(payment_id=payment_id, updated_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def listed(self, lines: Sequence[Listed]) -> int:
        """The list is right where a callback said something else about the same receipt."""
        new, row = 0, ReceivedMoneyRow
        by_receipt = {line.receipt: line for line in lines if not line.money.is_zero()}
        ordered = [by_receipt[receipt] for receipt in sorted(by_receipt)]
        for start in range(0, len(ordered), WRITTEN_AT_ONCE):
            values = [
                {
                    **self._values(line.provider, line.receipt, line.money, line.typed),
                    "happened_at": line.happened_at,
                    "listed_at": self._now,
                }
                for line in ordered[start : start + WRITTEN_AT_ONCE]
            ]
            written = insert(row).values(values)
            told = written.excluded
            found = self._session.execute(
                written.on_conflict_do_update(
                    index_elements=["provider", "receipt"],
                    set_={
                        "amount": told.amount,
                        "currency": told.currency,
                        "typed_account": told.typed_account,
                        "payment_id": case(
                            (row.typed_account == told.typed_account, row.payment_id)
                        ),
                        "happened_at": told.happened_at,
                        "listed_at": self._now,
                        "looked_at": None,
                        "updated_at": self._now,
                    },
                    where=row.listed_at.is_(None),
                ).returning(row.created_at)
            )
            new += sum(created_at == self._now for (created_at,) in found)
        return new

    def _values(self, provider: str, receipt: str, money: Money, typed: str) -> dict[str, Any]:
        return {
            "id": uuid4(),
            "provider": provider,
            "receipt": receipt,
            "amount": money.amount,
            "currency": money.currency,
            "typed_account": typed,
            "created_at": self._now,
            "updated_at": self._now,
        }

    def to_place(self, limit: int) -> Sequence[UUID]:
        row = ReceivedMoneyRow
        statement = select(row.id).where(row.listed_at.is_not(None), row.looked_at.is_(None))
        return self._session.scalars(statement.order_by(row.created_at, row.id).limit(limit)).all()

    def lock(self, received_id: UUID) -> Received | None:
        row = self._session.scalars(
            select(ReceivedMoneyRow)
            .where(ReceivedMoneyRow.id == received_id)
            .with_for_update()
            .execution_options(**WHOLE_ROW)
        ).one_or_none()
        if row is None:
            return None
        return Received(
            row.id,
            row.provider,
            row.receipt,
            Money(row.amount, row.currency),
            row.typed_account,
            row.payment_id,
            row.listed_at,
            row.ended_at,
        )

    def looked_at(self, received_id: UUID, payment_id: UUID | None) -> None:
        self._session.execute(
            update(ReceivedMoneyRow)
            .where(ReceivedMoneyRow.id == received_id)
            .values(payment_id=payment_id, looked_at=self._now, updated_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def end(self, received_id: UUID, payment_id: UUID | None, person_id: UUID | None) -> None:
        self._session.execute(
            update(ReceivedMoneyRow)
            .where(ReceivedMoneyRow.id == received_id)
            .values(
                payment_id=payment_id,
                ended_at=self._now,
                ended_by_id=person_id,
                updated_at=self._now,
            )
            .execution_options(synchronize_session=False)
        )

    def belongs_to(self, provider: str, receipt: str, typed: str) -> UUID | None:
        row = PaymentRow
        named = and_(
            row.reported_receipt == receipt, row.account_reference == read_reference(typed)
        )
        statement = select(row.id).where(
            row.provider == provider,
            row.direction == "in",
            or_(row.confirmed_receipt == receipt, named),
        )
        best_first = statement.order_by(row.confirmed_receipt.is_(None), row.created_at).limit(1)
        return self._session.scalars(within(best_first, row, EVERYONE)).one_or_none()


class SqlSweeps:
    def __init__(self, session: Session) -> None:
        self._session = session

    def begin(self, provider: str, now: datetime) -> Sweep | None:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"provider_sweep:{provider}")))
        )
        row = ProviderSweepRow
        last = self._session.scalars(
            select(row).where(row.provider == provider).order_by(row.created_at.desc()).limit(1)
        ).one_or_none()
        if last is not None and now < last.created_at + SWEPT_EVERY:
            return None
        known_until = self._session.scalar(
            select(func.max(row.created_at)).where(
                row.provider == provider, row.finished_at.is_not(None)
            )
        )
        read_all = self._session.scalar(
            select(func.max(row.created_at)).where(
                row.provider == provider, row.created_at - row.since >= SWEPT_AT_FIRST
            )
        )
        reads_little = known_until and read_all and now < read_all + ALL_OF_IT_EVERY
        since = known_until - SEEN_TWICE if known_until and reads_little else now - SWEPT_AT_FIRST
        sweep = Sweep(uuid4(), since)
        self._session.add(
            row(id=sweep.id, provider=provider, since=since, created_at=now, updated_at=now)
        )
        self._session.flush()
        return sweep

    def finish(self, sweep_id: UUID, lines: int, new: int, now: datetime) -> None:
        self._ended(sweep_id, finished_at=now, lines=lines, new_lines=new, updated_at=now)

    def fail(self, sweep_id: UUID, now: datetime) -> None:
        self._ended(sweep_id, failed_at=now, updated_at=now)

    def _ended(self, sweep_id: UUID, **values: Any) -> None:
        self._session.execute(
            update(ProviderSweepRow)
            .where(ProviderSweepRow.id == sweep_id)
            .values(**values)
            .execution_options(synchronize_session=False)
        )


class SqlRefundOrders:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def add(self, order: RefundOrder) -> None:
        self._session.execute(
            insert(RefundOrderRow).values(
                id=order.id,
                payment_id=order.payment_id,
                received_money_id=order.received_id,
                parcel_id=order.parcel_id,
                follows_id=order.follows,
                claim_id=order.claim_id,
                amount=order.money.amount,
                currency=order.money.currency,
                reason=order.reason.value,
                way=order.way.value,
                asked_by_id=order.asked_by,
                created_at=order.created_at,
                updated_at=self._now,
                **_how_far(order),
            )
        )

    def save(self, order: RefundOrder) -> None:
        self._session.execute(
            update(RefundOrderRow)
            .where(RefundOrderRow.id == order.id)
            .values(**_how_far(order), updated_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def lock(self, order_id: UUID) -> RefundOrder | None:
        row = self._session.scalars(
            select(RefundOrderRow)
            .where(RefundOrderRow.id == order_id)
            .with_for_update()
            .execution_options(**WHOLE_ROW)
        ).one_or_none()
        return order_of(row) if row else None

    def is_returning(self, received_id: UUID) -> bool:
        row = RefundOrderRow
        found = select(row.id).where(
            row.received_money_id == received_id, row.standing.in_(_COUNTS), row.ended_at.is_(None)
        )
        return self._session.scalar(select(exists(found))) is True

    def alone(self, payment_id: UUID | None, received_id: UUID | None) -> Money | None:
        row = RefundOrderRow
        of_it = row.payment_id == payment_id if payment_id else row.received_money_id == received_id
        return self._sum(of_it, row.asked_by_id.is_not(None), *_ALONE)

    def alone_since(self, person_id: UUID, moment: datetime) -> Money | None:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"refunds_of:{person_id}")))
        )
        row = RefundOrderRow
        return self._sum(row.asked_by_id == person_id, row.created_at > moment, *_ALONE)

    def for_parcel(self, parcel_id: UUID) -> Money | None:
        return self._sum(RefundOrderRow.parcel_id == parcel_id)

    def _sum(self, *conditions: ColumnElement[bool]) -> Money | None:
        row = RefundOrderRow
        statement = (
            select(func.sum(row.amount), row.currency)
            .where(row.standing.in_(_COUNTS), *conditions)
            .group_by(row.currency)
        )
        found = self._session.execute(statement).one_or_none()
        return Money(*found) if found else None

    def is_receipt_known(self, receipt: str) -> bool:
        came = select(ReceivedMoneyRow.id).where(ReceivedMoneyRow.receipt == receipt)
        paid = within(
            select(PaymentRow.id).where(
                or_(PaymentRow.confirmed_receipt == receipt, PaymentRow.reported_receipt == receipt)
            ),
            PaymentRow,
            EVERYONE,
        )
        went = select(RefundOrderRow.id).where(RefundOrderRow.receipt == receipt)
        out = within(
            select(PayoutOrderRow.id).where(PayoutOrderRow.receipt == receipt),
            PayoutOrderRow,
            EVERYONE,
        )
        known = or_(exists(came), exists(paid), exists(went), exists(out))
        return self._session.scalar(select(known)) is True


_COUNTS = [
    standing.value
    for standing in RefundStanding
    if standing not in (RefundStanding.DECLINED, RefundStanding.FAILED)
]

_ALONE = (
    RefundOrderRow.decided_by_id.is_(None),
    RefundOrderRow.claim_id.is_(None),
    RefundOrderRow.standing != RefundStanding.WAITS_FOR_SECOND.value,
)


def _how_far(order: RefundOrder) -> dict[str, Any]:
    return {
        "standing": order.standing.value,
        "decided_by_id": order.decided_by,
        "decided_at": order.decided_at,
        "returned_by_id": order.returned_by,
        "receipt": order.receipt,
        "ended_at": order.ended_at,
    }


class ParcelsWaiting:
    def __init__(self, session: Session) -> None:
        self._session = session

    def waits_to_leave(self, parcel_id: UUID) -> bool:
        return waits_to_leave(self._session, parcel_id)


class RefundLimitFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def alone_up_to(self, moment: datetime) -> Decimal:
        found: Decimal = self._values.value(PAYMENT_REFUND_ALONE_UP_TO, at=moment)
        return found

    def alone_in_a_day(self, moment: datetime) -> Decimal:
        found: Decimal = self._values.value(PAYMENT_REFUND_ALONE_IN_A_DAY, at=moment)
        return found


class TimesFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, moment: datetime) -> PaymentTimes:
        value = partial(self._values.value, at=moment)
        return PaymentTimes(
            timedelta(seconds=value(PAYMENT_CALLBACK_WAIT_SECONDS)),
            timedelta(hours=value(PAYMENT_UNKNOWN_DEADLINE_HOURS)),
            QUERIES,
        )


def _how_it_stands(bill: FeeBill) -> dict[str, Any]:
    return {
        "status": bill.status.value,
        "paid_by_payment_id": bill.paid_by,
        "ended_at": bill.ended_at,
    }


def _bill(
    row: FeeBillRow,
    lines: Sequence[FeeBillLineRow],
    parts: Mapping[UUID, Sequence[FeeBillPartRow]],
) -> FeeBill:
    return FeeBill(
        id=row.id,
        seller_id=row.organisation_id,
        reference=row.reference,
        lines=tuple(
            BillLine(
                line.parcel_id,
                Money(line.amount, row.currency),
                tuple(
                    BillPart(
                        part.label,
                        Money(part.amount, row.currency),
                        part.payee_organisation_id,
                        TakenAs(part.taken_as),
                    )
                    for part in parts[line.id]
                ),
            )
            for line in lines
        ),
        asked_by=row.asked_by_id,
        created_at=row.created_at,
        status=BillStatus(row.status),
        paid_by=row.paid_by_payment_id,
        ended_at=row.ended_at,
    )
