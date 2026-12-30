"""Takes no money. For development, where no account exists: the last two digits of the phone say
how the payment ends."""

from collections.abc import Sequence
from datetime import datetime, timedelta
from uuid import uuid4

from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptRefused,
    PromptReply,
    PromptUnanswered,
    ProviderEvent,
    QueryAsked,
    StatusAnswer,
    Verdict,
)
from app.features.payments.domain.terms import PaymentMethod
from app.features.payments.ports import (
    Listed,
    PayoutRequest,
    PromptRequest,
    RefundRequest,
    StatusQuery,
    Transfer,
    UnreadableReport,
)
from app.shared.clock import Clock

NAME = "pretend"
PAYS_AFTER = timedelta(seconds=8)
ENDINGS = {
    "01": (Verdict.CANCELLED, Because.CANCELLED_BY_PAYER),
    "02": (Verdict.FAILED, Because.WRONG_PIN),
    "03": (Verdict.FAILED, Because.NOT_ENOUGH_MONEY),
    "04": (Verdict.EXPIRED, Because.PHONE_NOT_REACHED),
}
NEVER_SAID, DOWN, NO_REPLY = "05", "06", "07"


class PretendTill:
    name = NAME

    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def request_prompt(self, request: PromptRequest) -> PromptReply:
        ending = (request.payer_phone or "")[-2:]
        if ending == DOWN:
            return PromptRefused(Because.PROVIDER_DOWN)
        if ending == NO_REPLY:
            return PromptUnanswered()
        return PromptAccepted(f"{uuid4().hex}-{ending}")

    @property
    def can_refund(self) -> bool:
        """Nobody would ever say how it ended, so a person returns it."""
        return False

    def request_refund(self, request: RefundRequest) -> PromptReply:
        return PromptRefused(Because.NOT_SAID)

    def can_pay_out(self, money: Money) -> bool:
        return False

    def request_payout(self, request: PayoutRequest) -> PromptReply:
        return PromptRefused(Because.NOT_SAID)

    def query_status(self, query: StatusQuery) -> StatusAnswer | QueryAsked:
        now, reference = self._clock.now(), query.prompt_reference or ""
        ending = reference[-2:] if query.method is PaymentMethod.MPESA_STK else ""
        too_early = query.begun_at is not None and now < query.begun_at + PAYS_AFTER
        if not reference or too_early or ending == NEVER_SAID:
            return StatusAnswer(query.query_id, query.payment_id, NAME, Verdict.UNDECIDED, now)
        verdict, because = ENDINGS.get(ending, (Verdict.PAID, None))
        paid = verdict is Verdict.PAID
        amount: Money | None = query.money if paid else None
        receipt = (query.receipt or f"PRETEND{reference[:8]}") if paid else None
        return StatusAnswer(
            query.query_id,
            query.payment_id,
            NAME,
            verdict,
            now,
            reference,
            amount,
            receipt,
            because,
        )

    def received_since(self, moment: datetime) -> Sequence[Listed]:
        return ()

    def read_prompt_report(self, body: bytes) -> ProviderEvent:
        raise UnreadableReport

    def read_refund_report(self, body: bytes) -> ProviderEvent:
        raise UnreadableReport

    def read_payout_report(self, body: bytes) -> ProviderEvent:
        raise UnreadableReport

    def read_transfer_report(self, body: bytes) -> Transfer:
        raise UnreadableReport
