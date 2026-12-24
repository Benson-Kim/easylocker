"""What a payment provider can tell us, in our own words."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from app.features.payments.domain.errors import InvalidPaymentError
from app.features.payments.domain.money import Money
from app.features.payments.domain.times import require_aware


class Verdict(str, Enum):
    PAID = "paid"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    UNDECIDED = "undecided"


@dataclass(frozen=True)
class ProviderEvent:
    """A callback. Callbacks are unsigned, so this is a hint and never settles a payment."""

    event_id: str
    provider: str
    prompt_reference: str
    verdict: Verdict
    received_at: datetime
    amount: Money | None = None
    receipt: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        require_aware(self.received_at)
        if not self.event_id or not self.prompt_reference:
            raise InvalidPaymentError("a provider event has no id or reference")


@dataclass(frozen=True)
class StatusAnswer:
    """The provider's answer to our own query. An unlisted code or an error is UNDECIDED."""

    provider: str
    verdict: Verdict
    answered_at: datetime
    prompt_reference: str | None = None
    amount: Money | None = None
    receipt: str | None = field(default=None, repr=False)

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


@dataclass(frozen=True)
class PromptUnanswered:
    pass


PromptReply = PromptAccepted | PromptRefused | PromptUnanswered
