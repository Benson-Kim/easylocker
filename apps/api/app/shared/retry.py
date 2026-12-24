import random
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class RetryPolicy:
    """Keeps trying until the message is give_up_after old. None never gives up. min_attempts
    protects messages that aged while no worker was running."""

    give_up_after: timedelta | None = timedelta(hours=24)
    min_attempts: int = 5
    max_attempts: int | None = None
    base: timedelta = timedelta(seconds=2)
    cap: timedelta = timedelta(minutes=5)
    jitter: Callable[[], float] = random.random

    def exhausted(self, attempts: int, age: timedelta) -> bool:
        if self.max_attempts is not None and attempts >= self.max_attempts:
            return True
        if self.give_up_after is None or attempts < self.min_attempts:
            return False
        return age >= self.give_up_after

    def delay(self, attempts: int) -> timedelta:
        """Half the capped exponential step is fixed and half is random."""
        step: timedelta = min(self.cap, self.base * 2 ** min(attempts - 1, 30))
        return step / 2 + step / 2 * self.jitter()
