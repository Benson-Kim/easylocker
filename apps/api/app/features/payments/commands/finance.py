from uuid import UUID, uuid4

from app.features.payments.commands import refusals
from app.features.payments.commands.settling import HeldBill, Settling
from app.features.payments.domain.bill import BillStatus, FeeBill
from app.features.payments.domain.charging import transfer_for
from app.features.payments.domain.errors import NothingHeldError, PaymentError
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.payment import Payment
from app.features.payments.domain.terms import Direction, PaymentSubject, SubjectKind
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import Cases, Payments, ReceivedMoney, RefundOrders
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved


class FinanceDesk:
    """A person of finance puts money where it belongs. They can only use money that the provider
    itself has listed or confirmed, and only for exactly the amount that is due."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        settling: Settling,
        payments: Payments,
        received: ReceivedMoney,
        cases: Cases,
        orders: RefundOrders,
        audit: AuditTrail,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._settling = settling
        self._payments = payments
        self._received = received
        self._cases = cases
        self._orders = orders
        self._audit = audit
        self._uninvolved = uninvolved

    def permit(self) -> None:
        self._policy.settle(self._context.actor)

    def assign(self, received_id: UUID, bill_id: UUID) -> None:
        """This money was meant for that bill, whatever the payer typed."""
        self.permit()
        held = self._held(PaymentSubject(SubjectKind.FEE_BILL, bill_id))
        money = self._received.lock(received_id)
        if money is None:
            raise refusals.not_found()
        is_taken = money.payment_id is not None or money.ended_at is not None
        if is_taken or self._orders.is_returning(received_id):
            raise refusals.has_an_owner()
        if money.listed_at is None:
            raise refusals.not_listed_yet()
        bill = held.bill
        if bill.status is BillStatus.PAID:
            raise refusals.bill_was_paid()
        if money.money != bill.total:
            raise refusals.another_amount(bill.total)
        if any(payment.is_underway for payment in held.payments):
            raise refusals.payment_underway(bill.id)
        payment = self._confirmed(held, bill, money.provider, money.receipt)
        self._received.end(received_id, payment.id, self._context.actor.id)
        self._note("received_money.assigned", Subject("received_money", received_id), bill, payment)

    def ask_again(self, case_id: UUID) -> None:
        """Another round of questions about a payment that nobody could answer."""
        held, payment = self._of_case(case_id)
        if not payment.is_open:
            raise refusals.nothing_to_ask()
        held.saved(payment, payment.renew_queries().events)
        self._note("finance_case.asked_again", Subject("finance_case", case_id), held.bill, payment)

    def accept(self, case_id: UUID) -> None:
        """Money that came late pays the bill after all."""
        held, payment = self._of_case(case_id)
        if held.bill.status is BillStatus.PAID:
            raise refusals.bill_was_paid()
        try:
            events = payment.accept_held_money(self._context.now()).events
        except NothingHeldError:
            raise refusals.has_an_owner() from None
        except PaymentError:
            raise refusals.another_amount(held.bill.total) from None
        held.saved(payment, events)
        self._cases.close(payment.id, HELD, self._context.now())
        self._note("finance_case.accepted", Subject("finance_case", case_id), held.bill, payment)

    def _of_case(self, case_id: UUID) -> tuple[HeldBill, Payment]:
        self.permit()
        payment_id = self._cases.payment_of(case_id)
        if payment_id is None:
            raise refusals.not_found()
        held = self._held(self._payments.subject_of(payment_id))
        payment = held.find(payment_id)
        if payment is None or payment.terms.direction is Direction.OUT:
            raise refusals.nothing_to_ask()
        return held, payment

    def _held(self, subject: PaymentSubject | None) -> HeldBill:
        held = self._settling.hold(subject)
        if held is None:
            raise refusals.bill_not_found()
        self._uninvolved.require(Subject("fee_bill", held.bill.id), self._context.actor.id)
        return held

    def _confirmed(self, held: HeldBill, bill: FeeBill, provider: str, receipt: str) -> Payment:
        now = self._context.now()
        payment = transfer_for(bill, provider, receipt, now)
        held.add(payment)
        held.saved(payment, payment.apply_listed(uuid4(), bill.total, receipt, now).events)
        return payment

    def _note(self, action: str, subject: Subject, bill: FeeBill, payment: Payment) -> None:
        facts = {"bill_id": str(bill.id), "payment_id": str(payment.id)}
        self._audit.record(AuditRecord(action, subject, facts))


HELD = (FinanceCaseReason.PAID_AFTER_CLOSING,)
