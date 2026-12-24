import random
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 8
    base: timedelta = timedelta(seconds=2)
    cap: timedelta = timedelta(minutes=5)
    jitter: Callable[[], float] = field(default=random.random)

    def exhausted(self, attempts: int) -> bool:
        return attempts >= self.max_attempts

    def delay(self, attempts: int) -> timedelta:
        """Half the capped exponential step is fixed and half is random."""
        step: timedelta = min(self.cap, self.base * 2 ** min(attempts - 1, 30))
        return step / 2 + step / 2 * self.jitter()


class RetryBudget:
    """A token bucket. First attempts are free, so a failing provider cannot starve new work."""

    def __init__(self, per_minute: int = 60) -> None:
        self._capacity = float(per_minute)
        self._tokens = self._capacity
        self._refilled_at: datetime | None = None

    def allows_retry(self, now: datetime) -> bool:
        if self._refilled_at is not None:
            elapsed = max(0.0, (now - self._refilled_at).total_seconds())
            self._tokens = min(self._capacity, self._tokens + elapsed * self._capacity / 60)
        self._refilled_at = now
        return self._tokens >= 1

    def spend(self) -> None:
        self._tokens -= 1
