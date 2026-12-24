from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import PaymentMethod
from app.features.payments.domain.provider import PromptReply, StatusAnswer


@dataclass(frozen=True)
class PromptRequest:
    payment_id: UUID
    idempotency_key: str
    money: Money
    method: PaymentMethod
    payer_phone: str | None = field(repr=False)


@dataclass(frozen=True)
class RefundRequest:
    payment_id: UUID
    idempotency_key: str
    money: Money
    original_receipt: str = field(repr=False)


@dataclass(frozen=True)
class StatusQuery:
    """The reference is missing when the provider never answered our request."""

    payment_id: UUID
    idempotency_key: str
    prompt_reference: str | None


class PaymentGateway(Protocol):
    """Expected trouble is an answer, not an exception.

    A request without a certain reply is PromptUnanswered. A query that fails, times out or brings
    a code nobody listed is UNDECIDED. Requests repeated with one key reach the payer once.
    """

    def request_prompt(self, request: PromptRequest) -> PromptReply: ...

    def request_refund(self, request: RefundRequest) -> PromptReply: ...

    def query_status(self, query: StatusQuery) -> StatusAnswer: ...
