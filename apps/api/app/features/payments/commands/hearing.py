from uuid import UUID

from app.features.payments.commands.settling import HeldBill, Settling
from app.features.payments.domain.charging import transfer_for
from app.features.payments.domain.payment import Payment, PaymentStatus
from app.features.payments.domain.provider import ProviderEvent, Verdict
from app.features.payments.domain.reference import read_reference
from app.features.payments.domain.terms import PaymentSubject, SubjectKind
from app.features.payments.ports import Bills, Payments, ReceivedMoney, Transfer
from app.shared.request_context import RequestContext


class Hearing:
    """What a callback says is written down and asked about. It settles nothing."""

    def __init__(
        self,
        context: RequestContext,
        settling: Settling,
        bills: Bills,
        payments: Payments,
        received: ReceivedMoney,
    ) -> None:
        self._context = context
        self._received = received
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
        if _known(held, event.receipt, besides=payment.id) is not None:
            self._payments.store_event(payment.id, event, None)
            return True
        outcome = payment.apply_event(event)
        self._payments.store_event(payment.id, event, None)
        held.saved(payment, outcome.events)
        return True

    def transfer_came(self, transfer: Transfer) -> bool:
        """False when it names no bill of ours. A prompt that is paid is told a second time in this
        way, under the same receipt, and that is the same money."""
        self._received.reported(transfer)
        reference = read_reference(transfer.typed)
        bill_id = self._bills.with_reference(reference) if reference else None
        subject = PaymentSubject(SubjectKind.FEE_BILL, bill_id) if bill_id else None
        held = self._settling.hold(subject)
        if held is None:
            self._payments.store_event(None, _event(transfer, transfer.receipt), transfer.typed)
            return False
        known = _known(held, transfer.receipt)
        if known is not None:
            self._received.placed(transfer.provider, transfer.receipt, known.id)
            return True
        payment = next((one for one in held.payments if _may_be_its(one, transfer)), None)
        if payment is None:
            payment = transfer_for(
                held.bill, transfer.provider, transfer.receipt, self._context.now()
            )
            held.add(payment)
        event = _event(transfer, payment.prompt_reference or transfer.receipt)
        outcome = payment.apply_event(event)
        self._payments.store_event(payment.id, event, transfer.typed)
        held.saved(payment, outcome.events)
        self._received.placed(transfer.provider, transfer.receipt, payment.id)
        return True


def _find(held: HeldBill | None, payment_id: UUID | None) -> Payment | None:
    return next((one for one in held.payments if one.id == payment_id), None) if held else None


def _known(held: HeldBill, receipt: str | None, besides: UUID | None = None) -> Payment | None:
    if receipt is None:
        return None
    return next(
        (
            one
            for one in held.payments
            if one.id != besides
            and receipt in (one.evidence.reported_receipt, one.evidence.confirmed_receipt)
        ),
        None,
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
