from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    ColumnElement,
    and_,
    case,
    exists,
    func,
    literal,
    or_,
    select,
    true,
    update,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.payments.domain.matching import (
    LINES_COME_LATE,
    LIST_REACHES_BACK,
    Difference,
    Finding,
    OpenDifference,
    begins,
    day_of,
)
from app.features.payments.domain.portal import PortalKind
from app.features.payments.tables import (
    DailyMatchRow,
    MatchDifferenceRow,
    PaymentRow,
    PayoutOrderRow,
    PortalLineRow,
    PortalStatementRow,
    ProviderSweepRow,
    ReceivedMoneyRow,
    RefundOrderRow,
)
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERYONE = Scope.all_organisations()
LOOKED_AT_WITHIN = timedelta(days=1)
ONE_DAY = timedelta(days=1)
RECEIPT = func.coalesce(PaymentRow.confirmed_receipt, PaymentRow.reported_receipt)
CAME = func.coalesce(PaymentRow.confirmed_amount, PaymentRow.amount)


class SqlMatches:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def next_day(self, provider: str, now: datetime) -> tuple[date, bool] | None:
        sweep, match = ProviderSweepRow, DailyMatchRow
        last = self._session.scalar(select(func.max(match.day)).where(match.provider == provider))
        first = self._session.scalar(
            select(func.min(sweep.created_at)).where(sweep.provider == provider)
        )
        if first is None:
            return None
        day = last + ONE_DAY if last else day_of(first)
        ends = begins(day + ONE_DAY)
        if now < ends:
            return None
        caught_up = select(sweep.id).where(
            sweep.provider == provider,
            sweep.finished_at.is_not(None),
            sweep.created_at >= ends + LINES_COME_LATE,
        )
        if self._session.scalar(select(exists(caught_up))):
            return day, not self._has_a_gap(provider, begins(day), ends)
        return (day, False) if now >= ends + LIST_REACHES_BACK else None

    def _has_a_gap(self, provider: str, begin: datetime, end: datetime) -> bool:
        """Readings overlap when the list could be read. Each reaches from `since` to when it was
        made."""
        row = ProviderSweepRow
        readings = self._session.execute(
            select(row.since, row.created_at)
            .where(
                row.provider == provider,
                row.finished_at.is_not(None),
                row.created_at >= begin,
                row.created_at < end + LINES_COME_LATE + LIST_REACHES_BACK,
            )
            .order_by(row.created_at)
        )
        known_until = begin
        for since, until in readings:
            reached = max(since, until - LIST_REACHES_BACK)
            if reached > known_until:
                return True
            known_until = max(known_until, until)
            if known_until >= end:
                return False
        return known_until < end

    def match(self, provider: str, day: date, *, is_whole: bool) -> int | None:
        begin, end = begins(day), begins(day + ONE_DAY)
        match_id = uuid4()
        added = self._session.execute(
            insert(DailyMatchRow)
            .values(
                id=match_id,
                provider=provider,
                day=day,
                is_whole=is_whole,
                created_at=self._now,
                updated_at=self._now,
                **self._sums(provider, begin, end),
            )
            .on_conflict_do_nothing()
            .returning(DailyMatchRow.id)
        ).first()
        if added is None:
            return None
        return sum(
            self._write(match_id, statement)
            for statement in (
                self._refunds_by_hand(begin, end),
                self._payouts_by_hand(begin, end),
                self._only_ours(provider, begin, end),
                self._other_amounts(provider, begin, end),
                self._only_theirs(provider, begin, end),
            )
        )

    def _sums(self, provider: str, begin: datetime, end: datetime) -> dict[str, Any]:
        money, paid, order = ReceivedMoneyRow, PaymentRow, RefundOrderRow
        lines = self._sum(
            select(func.count(), func.sum(money.amount)).where(
                money.provider == provider, money.listed_at >= begin, money.listed_at < end
            )
        )
        payments = self._sum(
            within(
                select(func.count(), func.sum(CAME)).where(_ours(provider, begin, end)),
                paid,
                EVERYONE,
            )
        )
        refunds = self._sum(
            select(func.count(), func.sum(order.amount)).where(
                order.standing == "done", order.ended_at >= begin, order.ended_at < end
            )
        )
        return {
            "lines": lines[0],
            "lines_total": lines[1],
            "payments": payments[0],
            "payments_total": payments[1],
            "refunds": refunds[0],
            "refunds_total": refunds[1],
        }

    def _sum(self, statement: Any) -> tuple[int, Decimal]:
        count, total = self._session.execute(statement).one()
        return count, total or Decimal("0.00")

    def _refunds_by_hand(self, begin: datetime, end: datetime) -> Any:
        row = RefundOrderRow
        return select(
            literal(Difference.REFUND_BY_HAND.value),
            literal(None),
            literal(None),
            literal(None),
            row.id,
            row.amount,
            literal(None),
            row.currency,
        ).where(
            row.standing == "done",
            row.returned_by_id.is_not(None),
            row.ended_at >= begin,
            row.ended_at < end,
        )

    def _payouts_by_hand(self, begin: datetime, end: datetime) -> Any:
        row = PayoutOrderRow
        statement = select(
            literal(Difference.PAYOUT_BY_HAND.value),
            row.id,
            literal(None),
            literal(None),
            literal(None),
            row.amount,
            literal(None),
            row.currency,
        ).where(
            row.standing == "done",
            row.returned_by_id.is_not(None),
            row.ended_at >= begin,
            row.ended_at < end,
        )
        return within(statement, row, EVERYONE)

    def _only_ours(self, provider: str, begin: datetime, end: datetime) -> Any:
        row = PaymentRow
        statement = select(
            literal(Difference.ONLY_OURS.value),
            literal(None),
            row.id,
            literal(None),
            literal(None),
            CAME,
            literal(None),
            row.currency,
        ).where(_ours(provider, begin, end), ~exists(_its_line()))
        return within(statement, row, EVERYONE)

    def _other_amounts(self, provider: str, begin: datetime, end: datetime) -> Any:
        """Also when only the line is of this day."""
        row, money = PaymentRow, ReceivedMoneyRow
        came_in = and_(money.listed_at >= begin, money.listed_at < end)
        statement = (
            select(
                literal(Difference.OTHER_AMOUNT.value),
                literal(None),
                row.id,
                literal(None),
                literal(None),
                CAME,
                money.amount,
                row.currency,
            )
            .join(money, and_(money.provider == row.provider, money.receipt == RECEIPT))
            .where(
                row.direction == "in",
                row.provider == provider,
                row.confirmed_at.is_not(None),
                money.listed_at.is_not(None),
                or_(came_in, _ours(provider, begin, end)),
                or_(money.amount != CAME, row.currency != money.currency),
            )
        )
        return within(statement, row, EVERYONE)

    def _only_theirs(self, provider: str, begin: datetime, end: datetime) -> Any:
        row = ReceivedMoneyRow
        return select(
            literal(Difference.ONLY_THEIRS.value),
            literal(None),
            literal(None),
            row.id,
            literal(None),
            literal(None),
            row.amount,
            row.currency,
        ).where(
            row.provider == provider,
            row.listed_at >= begin,
            row.listed_at < end,
            row.payment_id.is_(None),
            row.ended_at.is_(None),
        )

    def _write(self, match_id: UUID, statement: Any) -> int:
        found = self._session.execute(statement).all()
        if not found:
            return 0
        rows = [
            {
                "id": uuid4(),
                "daily_match_id": match_id,
                "kind": kind,
                "payment_id": payment_id,
                "received_money_id": received_id,
                "refund_order_id": order_id,
                "payout_order_id": payout_id,
                "ours": ours,
                "theirs": theirs,
                "currency": currency,
                "due_at": self._now + LOOKED_AT_WITHIN,
                "created_at": self._now,
                "updated_at": self._now,
            }
            for kind, payout_id, payment_id, received_id, order_id, ours, theirs, currency in found
        ]
        written = self._session.execute(
            insert(MatchDifferenceRow).on_conflict_do_nothing().returning(MatchDifferenceRow.id),
            rows,
        )
        return len(written.all())

    def match_portal(self, statement_id: UUID, provider: str) -> int:
        """Charges are M-Pesa's own. Anything else that went out and has no refund and no payout
        here needs a person, a transfer to our bank too."""
        line = PortalLineRow
        found = self._session.execute(
            select(line.id, line.is_out, line.amount, line.currency).where(
                line.portal_statement_id == statement_id,
                line.kind != PortalKind.CHARGE.value,
                ~_is_known_here(),
            )
        ).all()
        if not found:
            return 0
        written = self._session.execute(
            insert(MatchDifferenceRow).on_conflict_do_nothing().returning(MatchDifferenceRow.id),
            [
                {
                    "id": uuid4(),
                    "kind": (
                        Difference.GONE_WITHOUT_US if is_out else Difference.CAME_WITHOUT_US
                    ).value,
                    "portal_line_id": line_id,
                    "theirs": amount,
                    "currency": currency,
                    "due_at": self._now + LOOKED_AT_WITHIN,
                    "created_at": self._now,
                    "updated_at": self._now,
                }
                for line_id, is_out, amount, currency in found
            ],
        )
        return len(written.all())

    def close_settled(self) -> int:
        row = MatchDifferenceRow
        has_line = within(
            select(PaymentRow.id).where(PaymentRow.id == row.payment_id, exists(_its_line())),
            PaymentRow,
            EVERYONE,
        )
        has_owner = select(ReceivedMoneyRow.id).where(
            ReceivedMoneyRow.id == row.received_money_id,
            or_(ReceivedMoneyRow.payment_id.is_not(None), ReceivedMoneyRow.ended_at.is_not(None)),
        )
        is_written_down = select(PortalLineRow.id).where(
            PortalLineRow.id == row.portal_line_id, _is_known_here()
        )
        refund = select(RefundOrderRow.id).where(
            RefundOrderRow.id == row.refund_order_id,
            exists(
                _in_the_portal(
                    RefundOrderRow.receipt, RefundOrderRow.amount, RefundOrderRow.returned_by_id
                )
            ),
        )
        payout = within(
            select(PayoutOrderRow.id).where(
                PayoutOrderRow.id == row.payout_order_id,
                exists(
                    _in_the_portal(
                        PayoutOrderRow.receipt,
                        PayoutOrderRow.amount,
                        PayoutOrderRow.returned_by_id,
                    )
                ),
            ),
            PayoutOrderRow,
            EVERYONE,
        )
        is_settled = case(
            (row.kind == Difference.REFUND_BY_HAND.value, exists(refund)),
            (row.kind == Difference.PAYOUT_BY_HAND.value, exists(payout)),
            (row.portal_line_id.is_not(None), exists(is_written_down)),
            (row.kind == Difference.ONLY_OURS.value, exists(has_line)),
            (row.kind == Difference.ONLY_THEIRS.value, exists(has_owner)),
            else_=False,
        )
        closed = self._session.execute(
            update(row)
            .where(row.closed_at.is_(None), is_settled)
            .values(closed_at=self._now, updated_at=self._now)
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        return len(closed.all())

    def lock(self, difference_id: UUID) -> OpenDifference | None:
        row = self._session.scalars(
            select(MatchDifferenceRow)
            .where(MatchDifferenceRow.id == difference_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        order = (
            self._session.get(RefundOrderRow, row.refund_order_id) if row.refund_order_id else None
        )
        payment_id = order.payment_id if order else row.payment_id
        if row.portal_line_id is not None:
            payment_id = self._payment_named_by(row.portal_line_id)
        payout = self._payout(row.payout_order_id) if row.payout_order_id else None
        recorder = order.returned_by_id if order else payout.returned_by_id if payout else None
        return OpenDifference(
            row.id,
            Difference(row.kind),
            self._bill_of(payment_id) if payment_id else None,
            recorder,
            row.closed_at,
            Finding(row.finding) if row.finding else None,
            row.found_by_id,
            row.found_at,
        )

    def save(self, difference: OpenDifference) -> None:
        self._session.execute(
            update(MatchDifferenceRow)
            .where(MatchDifferenceRow.id == difference.id)
            .values(
                finding=difference.finding.value if difference.finding else None,
                found_by_id=difference.found_by,
                found_at=difference.found_at,
                closed_at=difference.closed_at,
                updated_at=self._now,
            )
            .execution_options(synchronize_session=False)
        )

    def _payment_named_by(self, line_id: UUID) -> UUID | None:
        """A reversal names the payment that it takes back."""
        line, row = PortalLineRow, PaymentRow
        statement = (
            select(row.id)
            .join(line, row.confirmed_receipt == line.about_receipt)
            .where(line.id == line_id, row.direction == "in")
        )
        return self._session.scalars(within(statement, row, EVERYONE)).first()

    def _payout(self, order_id: UUID) -> PayoutOrderRow | None:
        row = PayoutOrderRow
        wanted = within(select(row).where(row.id == order_id), row, EVERYONE)
        return self._session.scalars(wanted).one_or_none()

    def _bill_of(self, payment_id: UUID) -> UUID | None:
        row = PaymentRow
        statement = select(row.subject_id).where(row.id == payment_id)
        return self._session.scalars(within(statement, row, EVERYONE)).one_or_none()


def _ours(provider: str, begin: datetime, end: datetime) -> ColumnElement[bool]:
    row = PaymentRow
    return and_(
        row.direction == "in",
        row.provider == provider,
        row.confirmed_at >= begin,
        row.confirmed_at < end,
    )


def _its_line() -> Any:
    money = ReceivedMoneyRow
    return select(money.id).where(
        money.provider == PaymentRow.provider,
        money.receipt == RECEIPT,
        money.listed_at.is_not(None),
    )


def _is_known_here() -> ColumnElement[bool]:
    """Of a line of the portal, with the same amount."""
    line, refund, payout, money = PortalLineRow, RefundOrderRow, PayoutOrderRow, ReceivedMoneyRow
    came = select(money.id).where(
        money.provider == line.provider,
        money.receipt == line.receipt,
        money.listed_at.is_not(None),
        money.amount == line.amount,
    )
    given_back = select(refund.id).where(
        refund.receipt == line.receipt, refund.amount == line.amount
    )
    paid_out = within(
        select(payout.id).where(payout.receipt == line.receipt, payout.amount == line.amount),
        payout,
        EVERYONE,
    )
    return (
        case((line.is_out, or_(exists(given_back), exists(paid_out))), else_=exists(came)) == true()
    )


def _in_the_portal(receipt: Any, amount: Any, recorded_by: Any) -> Any:
    """Somebody else than the one who wrote the return down handed in a file in which no row is
    missing, and it has this one."""
    line, file = PortalLineRow, PortalStatementRow
    return (
        select(line.id)
        .join(file, file.id == line.portal_statement_id)
        .where(
            line.receipt == receipt,
            line.amount == amount,
            line.is_out,
            line.kind != PortalKind.CHARGE.value,
            file.is_unbroken,
            file.read_by_id.is_distinct_from(recorded_by),
        )
    )
