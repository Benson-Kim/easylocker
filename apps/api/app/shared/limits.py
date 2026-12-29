from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from app.shared.errors import TooManyRequests


@dataclass(frozen=True)
class Limit:
    """At most count attempts in any stretch of time as long as per."""

    name: str
    count: int
    per: timedelta

    def when_counting_alone(self) -> "Limit":
        """Each server counts only what it sees while the shared counter is unreachable, so each
        allows half."""
        return Limit(self.name, max(1, self.count // 2), self.per)


@dataclass(frozen=True)
class Sight:
    """What a look came to. new counts what was not seen in the shortest time yet. seen has the
    different things in each time, with the new ones. With a wait none of the new ones may be
    shown, and none of them was written down as seen."""

    new: int
    seen: tuple[int, ...]
    wait: timedelta | None


class RateLimiter(Protocol):
    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        """Counts one attempt, or returns how long to wait when the limit is reached."""

    def wait_left(self, limit: Limit, who: str) -> timedelta | None:
        """How long to wait when the limit is reached. Counts nothing."""

    def left(self, limit: Limit, who: str) -> int:
        """How many more attempts the limit allows now. Counts nothing."""

    def give_back(self, limit: Limit, who: str) -> None:
        """Takes the newest attempt back, for one that should not have counted."""

    def see(self, limits: Sequence[Limit], who: str, what: Collection[str]) -> Sight:
        """Counts different things, all of them or none. What was seen in the shortest time is
        free. The limits have one name and go from the shortest time to the longest."""


def count_attempt(limiter: RateLimiter, limit: Limit, who: str) -> None:
    """Counts one attempt, or raises TooManyRequests."""
    wait = limiter.wait_for(limit, who)
    if wait is not None:
        raise TooManyRequests(wait)
