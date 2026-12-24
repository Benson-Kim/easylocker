from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import PromptReply, QueryAsked, StatusAnswer
from app.features.payments.domain.terms import Direction, PaymentMethod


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
    """Enough for an adapter to choose the provider call that can answer.

    The reference is missing when the provider never answered our request or the payer started the
    payment. The receipt is missing until a callback or an answer brought one.
    """

    query_id: UUID
    payment_id: UUID
    idempotency_key: str
    direction: Direction
    method: PaymentMethod
    prompt_reference: str | None
    receipt: str | None = field(repr=False)
    account_reference: str | None = None


class PaymentGateway(Protocol):
    """Expected trouble is an answer, not an exception.

    The provider does not remove duplicates: every request may reach the payer again. Send each
    payment's request once, after `Payment.begin_prompt` is committed.

    A request without a certain reply is PromptUnanswered. PromptRefused is only for a reply that
    proves nothing was sent. A query that fails, times out or brings a code nobody listed is
    UNDECIDED. A provider that answers later returns QueryAsked, and its result becomes a
    StatusAnswer only when it carries the id of a query we sent and came from an allowed source.
    """

    def request_prompt(self, request: PromptRequest) -> PromptReply: ...

    def request_refund(self, request: RefundRequest) -> PromptReply: ...

    def query_status(self, query: StatusQuery) -> StatusAnswer | QueryAsked: ...
