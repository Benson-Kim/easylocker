from uuid import UUID, uuid4

from app.features.payments.commands.settling import HeldBill, Settling
from app.features.payments.domain.charging import note_transfer
from app.features.payments.domain.payment import Payment, PaymentStatus
from app.features.payments.domain.provider import ProviderEvent, Verdict
from app.features.payments.domain.reference import read_reference
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.features.payments.ports import Bills, Payments, Transfer
from app.shared.request_context import RequestContext


class Hearing:
    """What a callback says is written down and asked about. It settles nothing."""

    def __init__(
        self,
        context: RequestContext,
        settling: Settling,
        bills: Bills,
        payments: Payments,
    ) -> None:
        self._context = context
        self._settling = settling
        self._bills = bills
        self._payments = payments

    def prompt_answered(self, event: ProviderEvent) -> bool:
        """False when we know no such prompt. It is kept: the reply that names the prompt can be
        slower than the payer."""
        payment_id = self._payments.with_prompt(event.provider, event.prompt_reference)
        held = self._settling.hold(self._payments.subject_of(payment_id)) if payment_id else None
        payment = _find(held, payment_id)
        if held is None or payment is None:
            self._payments.store_event(None, event, None)
            return False
        if _is_known(held, event.receipt, besides=payment.id):
            self._payments.store_event(payment.id, event, None)
            return True
        outcome = payment.apply_event(event)
        self._payments.store_event(payment.id, event, None)
        held.saved(payment, outcome.events)
        return True

    def transfer_came(self, transfer: Transfer) -> bool:
        """False when it names no bill of ours. A prompt that is paid is told a second time in this
        way, under the same receipt, and that is the same money."""
        reference = read_reference(transfer.typed)
        bill_id = self._bills.with_reference(reference) if reference else None
        subject = PaymentSubject(SubjectKind.FEE_BILL, bill_id) if bill_id else None
        held = self._settling.hold(subject)
        if held is None:
            self._payments.store_event(None, _event(transfer, transfer.receipt), transfer.typed)
            return False
        if _is_known(held, transfer.receipt):
            return True
        payment = next((one for one in held.payments if _may_be_its(one, transfer)), None)
        if payment is None:
            payment = self._new(held, transfer)
        event = _event(transfer, payment.prompt_reference or transfer.receipt)
        outcome = payment.apply_event(event)
        self._payments.store_event(payment.id, event, transfer.typed)
        held.saved(payment, outcome.events)
        return True

    def _new(self, held: HeldBill, transfer: Transfer) -> Payment:
        bill = held.bill
        terms = PaymentTerms(
            subject=PaymentSubject(SubjectKind.FEE_BILL, bill.id),
            kind=PaymentKind.PLATFORM_FEE,
            direction=Direction.IN,
            money=bill.total,
            method=PaymentMethod.MPESA_PAYBILL,
            provider=transfer.provider,
            idempotency_key=f"transfer:{transfer.provider}:{transfer.receipt}",
            account_reference=bill.reference,
        )
        payment = note_transfer(uuid4(), terms, self._context.now())
        payment.prompt_reference = transfer.receipt
        held.add(payment)
        return payment


def _find(held: HeldBill | None, payment_id: UUID | None) -> Payment | None:
    return next((one for one in held.payments if one.id == payment_id), None) if held else None


def _is_known(held: HeldBill, receipt: str | None, besides: UUID | None = None) -> bool:
    return receipt is not None and any(
        receipt in (one.evidence.reported_receipt, one.evidence.confirmed_receipt)
        for one in held.payments
        if one.id != besides
    )


def _may_be_its(payment: Payment, transfer: Transfer) -> bool:
    """A prompt that went out and whose receipt we never heard, for the same amount."""
    may_be_paid = payment.is_open or payment.status is PaymentStatus.PAID
    return (
        not payment.terms.payer_starts
        and payment.prompt_sent_at is not None
        and may_be_paid
        and payment.evidence.receipt is None
        and payment.terms.money == transfer.money
    )


def _event(transfer: Transfer, prompt_reference: str) -> ProviderEvent:
    return ProviderEvent(
        provider=transfer.provider,
        prompt_reference=prompt_reference,
        verdict=Verdict.PAID,
        received_at=transfer.received_at,
        amount=transfer.money,
        receipt=transfer.receipt,
    )
