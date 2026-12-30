from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.features.payments.domain.errors import InvalidPaymentError

_ZERO = timedelta(0)


@dataclass(frozen=True)
class QueryBudget:
    """Each query of one payment waits twice as long as the one before, up to the longest wait."""

    max_per_payment: int
    first_wait: timedelta
    longest_wait: timedelta
    max_per_provider: int
    provider_window: timedelta

    def __post_init__(self) -> None:
        if min(self.max_per_payment, self.max_per_provider) < 1:
            raise InvalidPaymentError("a query budget allows at least one query")
        if min(self.first_wait, self.provider_window) <= _ZERO:
            raise InvalidPaymentError("a query budget needs waits longer than zero")
        if self.longest_wait < self.first_wait:
            raise InvalidPaymentError("the longest wait is shorter than the first")

    def wait_after(self, asked: int, jitter: float) -> timedelta:
        """`jitter` is a random share from 0 to 1 that adds up to half the wait again."""
        if not 0 <= jitter <= 1:
            raise InvalidPaymentError("the jitter must be between 0 and 1")
        wait = self.first_wait
        for _ in range(asked - 1):
            if wait >= self.longest_wait:
                break
            wait *= 2
        return min(wait, self.longest_wait) * (1 + jitter / 2)


@dataclass(frozen=True)
class QueryDecision:
    allowed: bool
    retry_at: datetime | None = None
    exhausted: bool = False


def decide_query(
    asked: int,
    next_query_at: datetime | None,
    provider_queries: Sequence[datetime],
    budget: QueryBudget,
    now: datetime,
) -> QueryDecision:
    """`provider_queries` are the times of recent queries to this provider, for any payment."""
    if asked >= budget.max_per_payment:
        return QueryDecision(allowed=False, exhausted=True)
    if next_query_at is not None and now < next_query_at:
        return QueryDecision(allowed=False, retry_at=next_query_at)
    recent = sorted(at for at in provider_queries if at > now - budget.provider_window)
    if len(recent) >= budget.max_per_provider:
        frees_at = recent[-budget.max_per_provider] + budget.provider_window
        return QueryDecision(allowed=False, retry_at=frees_at)
    return QueryDecision(allowed=True)
