from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from itertools import pairwise
from uuid import UUID

from sqlalchemy import ColumnElement, and_, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.features.parcels.queries import (
    UnpaidParcel,
    parcel_labels,
    parcels_numbered,
    unpaid_parcels,
    unpaid_total,
)
from app.features.payments.domain.bill import BillStatus
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.payment import RefundState, has_gone_silent
from app.features.payments.domain.progress import BillState, Progress, progress_of
from app.features.payments.domain.provider import Because
from app.features.payments.domain.refund import RefundReason, RefundStanding, RefundWay
from app.features.payments.domain.terms import Direction, PaymentMethod, SubjectKind
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import RefundNotice
from app.features.payments.tables import (
    FeeBillLineRow,
    FeeBillRow,
    FinanceCaseRow,
    PaymentRow,
    ProviderSweepRow,
    ReceivedMoneyRow,
    RefundOrderRow,
    payment_of,
    refunds_of,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within
from easylocker_rules import parse_tracking_number

EVERYONE = Scope.all_organisations()
LIST_REACHES_BACK = timedelta(hours=47)
GAPS_LOOKED_FOR = 1000
PARCEL_DIGITS = 5
BEFORE = timedelta(days=30)
"""How far back whoever agrees to a refund sees what the other one gave back."""
SETTLED_WITHIN = timedelta(days=1)
"""How long finance has for a refund before it is late."""
OVERDUE = timedelta(minutes=2)
"""A question that nobody has asked by then was lost on its way to the worker."""


@dataclass(frozen=True)
class BillPart:
    parcel_id: UUID
    tracking_number: str
    amount: Decimal


@dataclass(frozen=True)
class ByHand:
    """How to pay without a prompt: our PayBill, and what to type as the account."""

    paybill: str
    account: str
    amount: Decimal


@dataclass(frozen=True)
class GivenBack:
    """Goes to the number that paid. `at` is empty as long as it is on its way."""

    amount: Decimal
    at: datetime | None
    receipt: str | None = field(repr=False)


@dataclass(frozen=True)
class BillCard:
    id: UUID
    seller_id: UUID
    amount: Decimal
    currency: str
    state: BillState
    because: Because | None
    may_ask_again: bool
    by_hand: ByHand | None
    phone_ends_in: str | None
    asked_at: datetime | None
    paid_at: datetime | None
    created_at: datetime
    parcels: list[BillPart] = field(default_factory=list)
    given_back: list[GivenBack] = field(default_factory=list)


@dataclass(frozen=True)
class DueCard:
    """A parcel that does not travel before its fee is paid. `bill` is the one it is on, if any."""

    id: UUID
    tracking_number: str
    recipient_name: str = field(repr=False)
    amount: Decimal
    currency: str
    created_at: datetime
    bill: BillCard | None


@dataclass(frozen=True)
class DuePage:
    items: list[DueCard]
    next_cursor: str | None
    count: int
    total: Decimal


class FeeQueries:
    def __init__(self, session: Session, policy: PaymentPolicy, paybill: str | None) -> None:
        self._session = session
        self._policy = policy
        self._paybill = paybill

    def due(self, actor: Actor, paging: PageRequest, seller_id: UUID | None = None) -> DuePage:
        scope = self._of(actor, seller_id)
        page = unpaid_parcels(self._session, scope, paging)
        bills = self._bills_of(page.items)
        count, total = unpaid_total(self._session, scope)
        items = [
            DueCard(
                parcel.id,
                parcel.tracking_number,
                parcel.recipient_name,
                parcel.amount,
                parcel.currency,
                parcel.created_at,
                bills.get(parcel.id),
            )
            for parcel in page.items
        ]
        return DuePage(items, page.next_cursor, count, total)

    def bills(
        self, actor: Actor, paging: PageRequest, seller_id: UUID | None = None
    ) -> Page[BillCard]:
        row = FeeBillRow
        statement = within(select(row), row, self._of(actor, seller_id))
        page = fetch_page(
            self._session,
            statement,
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
        )
        return Page(self._cards(page.items), page.next_cursor)

    def _of(self, actor: Actor, seller_id: UUID | None) -> Scope:
        """Our staff can name a seller. A seller who names another one finds nothing."""
        scope = self._policy.read(actor)
        if seller_id is None:
            return scope
        if not scope.covers(seller_id):
            raise NotFound("This was not found.")
        return Scope.organisation(seller_id)

    def bill(self, actor: Actor, bill_id: UUID) -> BillCard:
        row = FeeBillRow
        statement = within(select(row).where(row.id == bill_id), row, self._policy.read(actor))
        found = self._session.scalars(statement).one_or_none()
        if found is None:
            raise NotFound("This bill was not found.", code="bill_not_found")
        return self._cards([found])[0]

    def _bills_of(self, parcels: Sequence[UnpaidParcel]) -> Mapping[UUID, BillCard]:
        line, bill = FeeBillLineRow, FeeBillRow
        held = within(
            select(line.parcel_id, line.fee_bill_id).where(
                line.parcel_id.in_([parcel.id for parcel in parcels]), line.is_held
            ),
            line,
            EVERYONE,
        )
        on = {parcel_id: bill_id for parcel_id, bill_id in self._session.execute(held)}
        rows = self._session.scalars(
            within(select(bill).where(bill.id.in_(set(on.values()))), bill, EVERYONE)
        ).all()
        cards = {card.id: card for card in self._cards(rows)}
        return {parcel_id: cards[bill_id] for parcel_id, bill_id in on.items()}

    def _cards(self, rows: Sequence[FeeBillRow]) -> list[BillCard]:
        """The caller has checked who may read these bills."""
        ids = [row.id for row in rows]
        payments = self._payments_of(ids)
        parts, given_back = self._parts_of(ids), self._given_back(ids)
        return [
            self._card(row, payments[row.id], parts[row.id], given_back.get(row.id, []))
            for row in rows
        ]

    def _given_back(self, bill_ids: Collection[UUID]) -> Mapping[UUID, list[GivenBack]]:
        row = PaymentRow
        statement = select(row).where(
            row.subject_kind == SubjectKind.FEE_BILL.value,
            row.subject_id.in_(bill_ids),
            row.direction == Direction.OUT.value,
            row.status.in_(["pending", "unknown", "paid"]),
        )
        found: dict[UUID, list[GivenBack]] = {}
        ordered = within(statement, row, EVERYONE).order_by(row.created_at, row.id)
        for refund in self._session.scalars(ordered):
            receipt = refund.confirmed_receipt or refund.reported_receipt
            went_at = refund.settled_at if refund.status == "paid" else None
            found.setdefault(refund.subject_id, []).append(
                GivenBack(refund.amount, went_at, receipt)
            )
        return found

    def _payments_of(self, bill_ids: Collection[UUID]) -> Mapping[UUID, list[PaymentRow]]:
        row = PaymentRow
        statement = select(row).where(
            row.subject_kind == SubjectKind.FEE_BILL.value,
            row.subject_id.in_(bill_ids),
            row.direction == "in",
        )
        found: dict[UUID, list[PaymentRow]] = {bill_id: [] for bill_id in bill_ids}
        ordered = within(statement, row, EVERYONE).order_by(row.created_at, row.id)
        for payment in self._session.scalars(ordered):
            found[payment.subject_id].append(payment)
        return found

    def _parts_of(self, bill_ids: Collection[UUID]) -> Mapping[UUID, list[BillPart]]:
        row = FeeBillLineRow
        statement = within(select(row).where(row.fee_bill_id.in_(bill_ids)), row, EVERYONE)
        lines = self._session.scalars(statement.order_by(row.created_at, row.id)).all()
        labels = parcel_labels(self._session, EVERYONE, [line.parcel_id for line in lines])
        found: dict[UUID, list[BillPart]] = {bill_id: [] for bill_id in bill_ids}
        for line in lines:
            number = labels[line.parcel_id].tracking_number
            found[line.fee_bill_id].append(BillPart(line.parcel_id, number, line.amount))
        return found

    def _card(
        self,
        row: FeeBillRow,
        payments: Sequence[PaymentRow],
        parts: list[BillPart],
        given_back: list[GivenBack],
    ) -> BillCard:
        progress = progress_of(BillStatus(row.status), [payment_of(one) for one in payments])
        last = payments[-1] if payments else None
        return BillCard(
            id=row.id,
            seller_id=row.organisation_id,
            amount=row.amount,
            currency=row.currency,
            state=progress.state,
            because=progress.because,
            may_ask_again=progress.may_ask_again,
            by_hand=self._by_hand(row, progress),
            phone_ends_in=last.payer_phone[-2:] if last and last.payer_phone else None,
            asked_at=last.created_at if last else None,
            paid_at=row.ended_at if row.status == BillStatus.PAID.value else None,
            created_at=row.created_at,
            parcels=parts,
            given_back=given_back,
        )

    def _by_hand(self, row: FeeBillRow, progress: Progress) -> ByHand | None:
        if not progress.may_pay_by_hand or self._paybill is None:
            return None
        return ByHand(self._paybill, row.reference, row.amount)


def is_fee_paid(session: Session, parcel_id: UUID) -> bool:
    """By the provider's own word. The parcel may not have heard of it yet."""
    line, bill = FeeBillLineRow, FeeBillRow
    statement = (
        select(line.id)
        .join(bill, bill.id == line.fee_bill_id)
        .where(line.parcel_id == parcel_id, line.is_held, bill.status == BillStatus.PAID.value)
    )
    scoped = within(within(statement, line, EVERYONE), bill, EVERYONE)
    return session.scalar(select(exists(scoped))) is True


def paid_for(session: Session, parcel_id: UUID, payment_id: UUID) -> tuple[Decimal, str] | None:
    """What this payment brought for this parcel."""
    line, bill = FeeBillLineRow, FeeBillRow
    statement = (
        select(line.amount, bill.currency)
        .join(bill, bill.id == line.fee_bill_id)
        .where(line.parcel_id == parcel_id, bill.paid_by_payment_id == payment_id)
    )
    scoped = within(within(statement, line, EVERYONE), bill, EVERYONE)
    found = session.execute(scoped).one_or_none()
    return (found[0], found[1]) if found else None


def waiting_payments(
    session: Session, sent_before: datetime, unknown_before: datetime, limit: int
) -> Sequence[UUID]:
    """Those that time alone changes: nobody has said anything, or it stays unknown too long."""
    row = PaymentRow
    silent = and_(
        row.status == "pending",
        or_(
            row.prompt_sent_at <= sent_before,
            and_(row.prompt_sent_at.is_(None), row.first_heard_at <= sent_before),
        ),
    )
    late = and_(
        row.status == "unknown",
        row.unknown_since <= unknown_before,
        ~row.cases_raised.contains(["unresolved"]),
    )
    statement = select(row.id).where(or_(silent, late)).order_by(row.created_at, row.id)
    return session.scalars(within(statement.limit(limit), row, EVERYONE)).all()


def unasked_payments(
    session: Session, now: datetime, most_questions: int, limit: int
) -> Sequence[UUID]:
    row = PaymentRow
    due = select(row.id).where(
        row.query_due,
        row.subject_kind == SubjectKind.FEE_BILL.value,
        row.queries_asked < most_questions,
        or_(
            row.next_query_at <= now - OVERDUE,
            and_(row.next_query_at.is_(None), row.updated_at <= now - OVERDUE),
        ),
    )
    ordered = within(due, row, EVERYONE).order_by(row.next_query_at.nulls_first(), row.id)
    return session.scalars(ordered.limit(limit)).all()


def first_parcel_of_bill(session: Session, bill_id: UUID) -> UUID | None:
    """All of them are of one seller."""
    row = FeeBillLineRow
    statement = select(row.parcel_id).where(row.fee_bill_id == bill_id).limit(1)
    return session.scalars(within(statement, row, EVERYONE)).one_or_none()


class NextStep(str, Enum):
    """What finance can do about a case."""

    ASK_AGAIN = "ask_again"
    ACCEPT = "accept"
    GIVE_BACK = "give_back"
    LOOK_IN_THE_PORTAL = "look_in_the_portal"
    """A refund that M-Pesa took and never answered. Record its receipt with the refund."""


@dataclass(frozen=True)
class CaseCard:
    id: UUID
    reason: FinanceCaseReason
    due_at: datetime
    is_late: bool
    created_at: datetime
    closed_at: datetime | None
    payment_id: UUID
    bill_id: UUID | None
    claim_id: UUID | None
    seller_id: UUID
    asked: Decimal
    came: Decimal | None
    currency: str
    method: PaymentMethod
    receipt: str | None = field(repr=False)
    steps: list[NextStep]


@dataclass(frozen=True)
class Meant:
    """The payer typed a parcel's number instead of the account. That is exact, and still for a
    person to decide."""

    parcel_id: UUID
    tracking_number: str
    bill_id: UUID | None


@dataclass(frozen=True)
class ReceivedCard:
    id: UUID
    receipt: str = field(repr=False)
    amount: Decimal
    currency: str
    typed_account: str = field(repr=False)
    happened_at: datetime | None
    is_listed: bool
    created_at: datetime
    meant: Meant | None


@dataclass(frozen=True)
class FinanceSummary:
    """`list_known_until` is how far we have read the provider's own list. When it stands still,
    money can have come that nobody knows of."""

    open_cases: int
    late_cases: int
    nobodys_count: int
    nobodys_total: Decimal
    open_refunds: int
    late_refunds: int
    list_known_until: datetime | None
    list_has_a_gap: bool


class RefundStep(str, Enum):
    APPROVE = "approve"
    DECLINE = "decline"
    RECORD = "record"
    """Return it in M-Pesa's portal, and write down the receipt of that."""


@dataclass(frozen=True)
class GivenBefore:
    """What the same person gave back to the same seller in the 30 days before, however it was
    agreed. Somebody who shares money with a seller shows here."""

    count: int
    total: Decimal


@dataclass(frozen=True)
class RefundCard:
    """`paid_receipt` is what to look for in the portal, and `receipt` what the refund got."""

    id: UUID
    reason: RefundReason
    way: RefundWay
    standing: RefundStanding
    amount: Decimal
    currency: str
    created_at: datetime
    due_at: datetime
    is_late: bool
    ended_at: datetime | None
    asked_by_id: UUID | None
    asked_by_name: str | None
    decided_by_id: UUID | None
    decided_by_name: str | None
    seller_id: UUID | None
    bill_id: UUID | None
    parcel_id: UUID | None
    tracking_number: str | None
    paid_amount: Decimal
    paid_receipt: str | None = field(repr=False)
    receipt: str | None = field(repr=False)
    steps: list[RefundStep]
    given_before: GivenBefore | None


@dataclass(frozen=True)
class PayerCard:
    refund_id: UUID
    phone: str | None = field(repr=False)


class FinanceQueries:
    """For our finance only. The policy is asked by each method."""

    def __init__(self, session: Session, policy: PaymentPolicy, now: datetime) -> None:
        self._session = session
        self._policy = policy
        self._now = now

    def cases(self, actor: Actor, paging: PageRequest, *, is_open: bool) -> Page[CaseCard]:
        self._policy.read_all(actor)
        row = FinanceCaseRow
        wanted = row.closed_at.is_(None) if is_open else row.closed_at.is_not(None)
        page = fetch_page(
            self._session,
            select(row).where(wanted),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=is_open,
        )
        ids = [case.payment_id for case in page.items]
        payments, refunds = self._payments(ids), refunds_of(self._session, ids)
        counted = self._counted(ids)
        cards = [self._case(case, payments, refunds, counted) for case in page.items]
        return Page(cards, page.next_cursor)

    def refunds(
        self, actor: Actor, paging: PageRequest, names_of: NamesOf, *, is_open: bool
    ) -> Page[RefundCard]:
        self._policy.read_all(actor)
        row = RefundOrderRow
        wanted = row.ended_at.is_(None) if is_open else row.ended_at.is_not(None)
        page = fetch_page(
            self._session,
            select(row).where(wanted),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=is_open,
        )
        orders = page.items
        people = {one for order in orders for one in (order.asked_by_id, order.decided_by_id)}
        names = names_of(self._session, [one for one in people if one is not None])
        payments = self._payments([order.payment_id for order in orders if order.payment_id])
        sent = self._payments([order.id for order in orders])
        money = self._received([o.received_money_id for o in orders if o.received_money_id])
        parcels = [order.parcel_id for order in orders if order.parcel_id]
        numbers = parcel_labels(self._session, EVERYONE, parcels)
        before = self._given_before([order.id for order in orders])
        cards = []
        for order in orders:
            original = payments.get(order.payment_id) if order.payment_id else None
            came = money.get(order.received_money_id) if order.received_money_id else None
            label = numbers.get(order.parcel_id) if order.parcel_id else None
            cards.append(
                RefundCard(
                    id=order.id,
                    reason=RefundReason(order.reason),
                    way=RefundWay(order.way),
                    standing=RefundStanding(order.standing),
                    amount=order.amount,
                    currency=order.currency,
                    created_at=order.created_at,
                    due_at=order.created_at + SETTLED_WITHIN,
                    is_late=order.ended_at is None
                    and order.created_at + SETTLED_WITHIN < self._now,
                    ended_at=order.ended_at,
                    asked_by_id=order.asked_by_id,
                    asked_by_name=names.get(order.asked_by_id) if order.asked_by_id else None,
                    decided_by_id=order.decided_by_id,
                    decided_by_name=names.get(order.decided_by_id) if order.decided_by_id else None,
                    seller_id=original.organisation_id if original else None,
                    bill_id=original.subject_id if original else None,
                    parcel_id=order.parcel_id,
                    tracking_number=label.tracking_number if label else None,
                    paid_amount=original.confirmed_amount or original.amount
                    if original
                    else order.amount,
                    paid_receipt=_receipt_of(original, came),
                    receipt=order.receipt,
                    steps=_refund_steps(order, sent.get(order.id), self._now),
                    given_before=_before(order, before),
                )
            )
        return Page(cards, page.next_cursor)

    def _given_before(self, order_ids: Collection[UUID]) -> Mapping[UUID, GivenBefore]:
        """Counted for those that a person asked for and that go to a known seller."""
        this, other = aliased(RefundOrderRow), aliased(RefundOrderRow)
        its, others = aliased(PaymentRow), aliased(PaymentRow)
        statement = (
            select(this.id, func.count(), func.sum(other.amount))
            .join(its, its.id == this.payment_id)
            .join(
                other,
                and_(
                    other.asked_by_id == this.asked_by_id,
                    other.id != this.id,
                    other.standing.in_(["due", "done"]),
                    other.created_at <= this.created_at,
                    other.created_at > this.created_at - BEFORE,
                ),
            )
            .join(
                others,
                and_(others.id == other.payment_id, others.organisation_id == its.organisation_id),
            )
            .where(this.id.in_(order_ids))
            .group_by(this.id)
        )
        scoped = within(within(statement, its, EVERYONE), others, EVERYONE)
        return {
            order_id: GivenBefore(count, total)
            for order_id, count, total in self._session.execute(scoped)
        }

    def payer_of(self, actor: Actor, order_id: UUID) -> PayerCard:
        """The number that a prompt went to. Of money by hand M-Pesa shows us only a part."""
        self._policy.read_all(actor)
        order = self._session.get(RefundOrderRow, order_id)
        if order is None:
            raise NotFound("This was not found.")
        payment_id = order.payment_id
        found = self._payments([payment_id]).get(payment_id) if payment_id else None
        return PayerCard(order.id, found.payer_phone if found else None)

    def _received(self, ids: Collection[UUID]) -> Mapping[UUID, ReceivedMoneyRow]:
        rows = self._session.scalars(select(ReceivedMoneyRow).where(ReceivedMoneyRow.id.in_(ids)))
        return {row.id: row for row in rows}

    def _counted(self, payment_ids: Collection[UUID]) -> frozenset[UUID]:
        """Those that paid their bill."""
        row = FeeBillRow
        statement = select(row.paid_by_payment_id).where(row.paid_by_payment_id.in_(payment_ids))
        found = self._session.scalars(within(statement, row, EVERYONE))
        return frozenset(one for one in found if one is not None)

    def nobodys(self, actor: Actor, paging: PageRequest) -> Page[ReceivedCard]:
        """Money that came in and that nobody has given to a bill, the oldest first."""
        self._policy.read_all(actor)
        row = ReceivedMoneyRow
        page = fetch_page(
            self._session,
            select(row).where(_is_nobodys()),
            paging,
            created_at=row.created_at.expression,
            row_id=row.id.expression,
            oldest_first=True,
        )
        meant = self._meant([money.typed_account for money in page.items])
        cards = [
            ReceivedCard(
                money.id,
                money.receipt,
                money.amount,
                money.currency,
                money.typed_account,
                money.happened_at,
                money.listed_at is not None,
                money.created_at,
                meant.get(money.typed_account),
            )
            for money in page.items
        ]
        return Page(cards, page.next_cursor)

    def summary(self, actor: Actor) -> FinanceSummary:
        self._policy.read_all(actor)
        case, money = FinanceCaseRow, ReceivedMoneyRow
        late = func.count().filter(case.due_at < self._now)
        cases = select(func.count(), late).where(case.closed_at.is_(None))
        open_cases, late_cases = self._session.execute(cases).one()
        nobodys = select(func.count(), func.coalesce(func.sum(money.amount), 0))
        count, total = self._session.execute(nobodys.where(_is_nobodys())).one()
        known_until, has_a_gap = self._known_list()
        order = RefundOrderRow
        old = func.count().filter(order.created_at < self._now - SETTLED_WITHIN)
        going_back = select(func.count(), old).where(order.ended_at.is_(None))
        open_refunds, late_refunds = self._session.execute(going_back).one()
        return FinanceSummary(
            open_cases,
            late_cases,
            count,
            Decimal(total),
            open_refunds,
            late_refunds,
            known_until,
            has_a_gap,
        )

    def _known_list(self) -> tuple[datetime | None, bool]:
        """The list reaches back two days. When nobody read it for longer, some of it is gone."""
        row = ProviderSweepRow
        newest = select(row).where(row.finished_at.is_not(None)).order_by(row.created_at.desc())
        last = self._session.scalars(newest.limit(GAPS_LOOKED_FOR)).all()
        if not last:
            return None, False
        read = [self._now, *(sweep.created_at for sweep in last)]
        has_a_gap = any(after - before > LIST_REACHES_BACK for after, before in pairwise(read))
        return last[0].created_at, has_a_gap

    def _payments(self, ids: Collection[UUID]) -> Mapping[UUID, PaymentRow]:
        statement = within(select(PaymentRow).where(PaymentRow.id.in_(ids)), PaymentRow, EVERYONE)
        return {row.id: row for row in self._session.scalars(statement)}

    def _case(
        self,
        case: FinanceCaseRow,
        payments: Mapping[UUID, PaymentRow],
        refunds: Mapping[UUID, Sequence[PaymentRow]],
        counted: frozenset[UUID],
    ) -> CaseCard:
        row = payments[case.payment_id]
        payment = payment_of(row, refunds=refunds.get(row.id, ()))
        came = row.held_amount or row.confirmed_amount
        is_going_back = any(line.state is RefundState.HELD for line in payment.refunds.values())
        steps = []
        if payment.terms.direction is Direction.OUT:
            steps.append(NextStep.LOOK_IN_THE_PORTAL)
        elif payment.is_open and payment.held_money is None:
            steps.append(NextStep.ASK_AGAIN)
        elif not is_going_back:
            if payment.held_money == payment.terms.money and not payment.is_open:
                steps.append(NextStep.ACCEPT)
            is_left = payment.held_money or not payment.refundable.is_zero()
            if is_left and payment.id not in counted:
                steps.append(NextStep.GIVE_BACK)
        return CaseCard(
            id=case.id,
            reason=FinanceCaseReason(case.reason),
            due_at=case.due_at,
            is_late=case.closed_at is None and case.due_at < self._now,
            created_at=case.created_at,
            closed_at=case.closed_at,
            payment_id=row.id,
            bill_id=row.subject_id if row.subject_kind == SubjectKind.FEE_BILL.value else None,
            claim_id=row.subject_id if row.subject_kind == SubjectKind.CLAIM.value else None,
            seller_id=row.organisation_id,
            asked=row.amount,
            came=came,
            currency=row.currency,
            method=payment.terms.method,
            receipt=payment.evidence.receipt,
            steps=steps if case.closed_at is None else [],
        )

    def _meant(self, typed: Collection[str]) -> Mapping[str, Meant]:
        numbers = {text: number for text in typed if (number := parse_tracking_number(text))}
        parcels = parcels_numbered(self._session, set(numbers.values()))
        line = FeeBillLineRow
        held = within(
            select(line.parcel_id, line.fee_bill_id).where(
                line.parcel_id.in_(parcels.values()), line.is_held
            ),
            line,
            EVERYONE,
        )
        bills = {parcel_id: bill_id for parcel_id, bill_id in self._session.execute(held)}
        return {
            text: Meant(parcels[number], number, bills.get(parcels[number]))
            for text, number in numbers.items()
            if number in parcels
        }


def _is_nobodys() -> ColumnElement[bool]:
    """What is on its way back is in the list of refunds."""
    row, order = ReceivedMoneyRow, RefundOrderRow
    going_back = select(order.id).where(
        order.received_money_id == row.id, order.standing.in_(["waits_for_second", "due"])
    )
    return and_(row.payment_id.is_(None), row.ended_at.is_(None), ~exists(going_back))


def _before(order: RefundOrderRow, known: Mapping[UUID, GivenBefore]) -> GivenBefore | None:
    if order.asked_by_id is None or order.payment_id is None:
        return None
    return known.get(order.id, GivenBefore(0, Decimal(0)))


def _receipt_of(payment: PaymentRow | None, money: ReceivedMoneyRow | None) -> str | None:
    if payment is not None:
        return payment.confirmed_receipt or payment.reported_receipt
    return money.receipt if money else None


def _refund_steps(
    order: RefundOrderRow, sent: PaymentRow | None, now: datetime
) -> list[RefundStep]:
    if order.standing == RefundStanding.WAITS_FOR_SECOND.value:
        return [RefundStep.APPROVE, RefundStep.DECLINE]
    if order.standing != RefundStanding.DUE.value:
        return []
    is_by_hand = order.way == RefundWay.BY_HAND.value
    is_silent = sent is not None and has_gone_silent(payment_of(sent), now)
    return [RefundStep.RECORD] if is_by_hand or is_silent else []


def refund_notice(session: Session, order_id: UUID) -> RefundNotice | None:
    """None when it has not gone back, or when nobody knows whose the money was."""
    order = session.get(RefundOrderRow, order_id)
    if order is None or order.payment_id is None or order.ended_at is None or not order.receipt:
        return None
    row, line = PaymentRow, FeeBillLineRow
    wanted = within(select(row).where(row.id == order.payment_id), row, EVERYONE)
    paid = session.scalars(wanted).one()
    on_bill = select(line.parcel_id).where(line.fee_bill_id == paid.subject_id)
    parcels = (
        [order.parcel_id]
        if order.parcel_id
        else session.scalars(within(on_bill, line, EVERYONE)).all()
    )
    labels = parcel_labels(session, EVERYONE, parcels)
    return RefundNotice(
        order.id,
        paid.organisation_id,
        order.amount,
        order.currency,
        tuple(sorted(label.tracking_number[-PARCEL_DIGITS:] for label in labels.values())),
        paid.payer_phone[-2:] if paid.payer_phone else None,
        order.ended_at,
    )
