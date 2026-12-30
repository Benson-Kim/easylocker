from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from functools import reduce
from uuid import UUID, uuid4

from app.features.payments.commands import refusals
from app.features.payments.commands.throttle import PromptThrottle
from app.features.payments.domain.bill import BillLine, BillStatus, FeeBill
from app.features.payments.domain.charging import open_charge
from app.features.payments.domain.errors import AlreadyPaidError, PromptUnresolvedError
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Payment
from app.features.payments.domain.reference import new_reference
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.features.payments.events import PROMPT_DUE
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import Bills, DueFee, FeesDue, Payments
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret

MOST_AT_ONCE = Money(Decimal(250_000), "KES")
"""The most that M-Pesa moves in one payment."""


@dataclass(frozen=True)
class AskForFees:
    """`expected_total` is the amount that was on the screen."""

    parcel_ids: tuple[UUID, ...]
    phone: Secret = field(repr=False)
    expected_total: Decimal


def subject_of(bill: FeeBill) -> PaymentSubject:
    return PaymentSubject(SubjectKind.FEE_BILL, bill.id)


class AskingForFees:
    """The seller asks us to send a prompt to a phone. Nothing is charged twice: a parcel is on one
    bill at a time, and a bill has one payment underway at a time."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        fees: FeesDue,
        bills: Bills,
        payments: Payments,
        outbox: Outbox,
        audit: AuditTrail,
        provider: str,
        random_below: Callable[[int], int],
    ) -> None:
        self._context = context
        self._policy = policy
        self._fees = fees
        self._bills = bills
        self._payments = payments
        self._outbox = outbox
        self._audit = audit
        self._provider = provider
        self._random_below = random_below

    def permit(self) -> None:
        self._policy.pay(self._context.actor)

    def ask(self, wanted: AskForFees, throttle: PromptThrottle) -> UUID:
        """The id of the new bill."""
        seller_id = self._seller()
        self._bills.hold_seller(seller_id)
        due = self._all_due(seller_id, wanted.parcel_ids)
        total = self._payable(due)
        if total.amount != wanted.expected_total:
            raise refusals.total_changed(total)
        self._free(wanted.parcel_ids)
        throttle.count(seller_id, wanted.phone)
        bill = self._new_bill(seller_id, due)
        self._charge(bill, wanted.phone, [])
        return bill.id

    def ask_again(self, bill_id: UUID, phone: Secret, throttle: PromptThrottle) -> UUID:
        """After a prompt that brought nothing, to the same phone or to another."""
        seller_id = self._seller()
        self._bills.hold_seller(seller_id)
        bill = self._bills.lock(bill_id, Scope.organisation(seller_id))
        if bill is None:
            raise refusals.bill_not_found()
        if bill.status is BillStatus.PAID:
            raise refusals.already_paid()
        if bill.status is BillStatus.CLOSED:
            raise refusals.bill_closed()
        earlier = list(self._payments.of(subject_of(bill)))
        if any(payment.is_underway for payment in earlier):
            raise refusals.payment_underway(bill.id)
        due = self._fees.among(seller_id, bill.parcel_ids)
        if {(fee.parcel_id, fee.money) for fee in due} != {
            (line.parcel_id, line.money) for line in bill.lines
        }:
            raise refusals.bill_closed()
        throttle.count(seller_id, phone)
        self._charge(bill, phone, earlier)
        return bill.id

    def _seller(self) -> UUID:
        seller_id = self._policy.pay(self._context.actor).organisation_id
        assert seller_id is not None  # noqa: S101
        return seller_id

    def _all_due(self, seller_id: UUID, parcel_ids: tuple[UUID, ...]) -> list[DueFee]:
        due = list(self._fees.among(seller_id, parcel_ids))
        missing = set(parcel_ids) - {fee.parcel_id for fee in due}
        if missing:
            raise refusals.nothing_due(missing)
        return due

    def _payable(self, due: list[DueFee]) -> Money:
        if len({fee.money.currency for fee in due}) != 1:
            raise refusals.one_currency_only()
        total = reduce(Money.plus, (fee.money for fee in due))
        if not total.is_whole():
            raise refusals.not_whole(total)
        if total.currency == MOST_AT_ONCE.currency and total.exceeds(MOST_AT_ONCE):
            raise refusals.too_much_at_once(MOST_AT_ONCE)
        return total

    def _free(self, parcel_ids: tuple[UUID, ...]) -> None:
        """A bill that nobody pays any more gives its parcels up for this one."""
        for bill in self._bills.open_with(parcel_ids):
            if any(payment.is_underway for payment in self._payments.of(subject_of(bill))):
                raise refusals.payment_underway(bill.id)
            bill.close(self._context.now())
            self._bills.save(bill)
            self._note("closed", bill)

    def _new_bill(self, seller_id: UUID, due: list[DueFee]) -> FeeBill:
        while True:
            bill = FeeBill(
                id=uuid4(),
                seller_id=seller_id,
                reference=new_reference(self._random_below),
                lines=tuple(BillLine(fee.parcel_id, fee.money, fee.parts) for fee in due),
                asked_by=self._context.actor.id,
                created_at=self._context.now(),
            )
            if self._bills.add(bill):
                self._note("made", bill)
                return bill

    def _charge(self, bill: FeeBill, phone: Secret, earlier: list[Payment]) -> None:
        terms = PaymentTerms(
            subject=subject_of(bill),
            kind=PaymentKind.CARRIAGE,
            direction=Direction.IN,
            money=bill.total,
            method=PaymentMethod.MPESA_STK,
            provider=self._provider,
            idempotency_key=f"bill:{bill.id}:{len(earlier) + 1}",
            payer_phone=phone.reveal(),
            account_reference=bill.reference,
        )
        try:
            charge = open_charge(uuid4(), terms, self._context.now(), earlier)
        except PromptUnresolvedError:
            raise refusals.payment_underway(bill.id) from None
        except AlreadyPaidError:
            raise refusals.already_paid() from None
        self._payments.add(charge.payment, bill.seller_id)
        self._outbox.enqueue(PROMPT_DUE, {}, subject=Subject("payment", charge.payment.id))
        self._note("asked", bill, payment_id=str(charge.payment.id))

    def _note(self, action: str, bill: FeeBill, **more: str) -> None:
        facts = {"amount": str(bill.total.amount), "parcels": len(bill.lines), **more}
        self._audit.record(AuditRecord(f"fee_bill.{action}", Subject("fee_bill", bill.id), facts))
