"""What a payment provider can tell us, in our own words."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from hashlib import sha256
from uuid import UUID

from app.features.payments.domain.errors import InvalidPaymentError
from app.features.payments.domain.money import Money
from app.features.payments.domain.times import require_aware


class Because(str, Enum):
    """Why no money moved, as far as it helps whoever pays."""

    NOT_ENOUGH_MONEY = "not_enough_money"
    WRONG_PIN = "wrong_pin"
    OVER_A_LIMIT = "over_a_limit"
    PHONE_NOT_REACHED = "phone_not_reached"
    NOT_ANSWERED = "not_answered"
    CANCELLED_BY_PAYER = "cancelled_by_payer"
    TOO_SOON_AGAIN = "too_soon_again"
    PROVIDER_DOWN = "provider_down"
    NOT_SAID = "not_said"


class Verdict(str, Enum):
    PAID = "paid"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    UNDECIDED = "undecided"


@dataclass(frozen=True)
class ProviderEvent:
    """A callback. Callbacks are unsigned, so this is a hint and never settles a payment."""

    provider: str
    prompt_reference: str
    verdict: Verdict
    received_at: datetime
    amount: Money | None = None
    receipt: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        require_aware(self.received_at)
        if not self.prompt_reference:
            raise InvalidPaymentError("a provider event has no reference")

    @property
    def event_id(self) -> str:
        """The provider sends no id, so the content is one: a resend matches, a new result not."""
        amount = f"{self.amount.amount:.2f}{self.amount.currency}" if self.amount else ""
        content = "\n".join((self.verdict.value, amount, self.receipt or ""))
        return f"{self.prompt_reference}:{sha256(content.encode()).hexdigest()[:32]}"


@dataclass(frozen=True)
class StatusAnswer:
    """The provider's answer to a query we sent, at once or later.

    An unlisted code or an error is UNDECIDED. Anything that cannot be tied to one of our queries
    is a ProviderEvent instead. `denies_report` is set when the provider was asked about the very
    receipt that a callback named, and does not know it.
    """

    query_id: UUID
    payment_id: UUID
    provider: str
    verdict: Verdict
    answered_at: datetime
    prompt_reference: str | None = None
    amount: Money | None = None
    receipt: str | None = field(default=None, repr=False)
    because: Because | None = None
    denies_report: bool = False

    def __post_init__(self) -> None:
        require_aware(self.answered_at)


@dataclass(frozen=True)
class PromptAccepted:
    prompt_reference: str

    def __post_init__(self) -> None:
        if not self.prompt_reference:
            raise InvalidPaymentError("an accepted prompt has no reference")


@dataclass(frozen=True)
class PromptRefused:
    """The provider said no and certainly did not act. Anything less certain is unanswered."""

    because: Because = Because.NOT_SAID


@dataclass(frozen=True)
class PromptUnanswered:
    pass


@dataclass(frozen=True)
class QueryAsked:
    """The provider took the query and will answer at our result address."""


PromptReply = PromptAccepted | PromptRefused | PromptUnanswered
