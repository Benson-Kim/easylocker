from app.features.buyers.commands.refusals import too_many_tries
from app.features.buyers.domain.limits import (
    LINKS_PER_PARCEL,
    OPENER_TRIES,
    TRIES_FROM_ONE_PLACE,
    TRIES_PER_ADDRESS,
    TRIES_PER_NUMBER,
    WRONG_OVERALL,
)
from app.shared.limits import Limit, RateLimiter
from app.shared.secret import Secret

EVERYBODY = "everybody"
Counted = tuple[Limit, str]


class Tries:
    """The tries on one number, counted before anybody looks whether they are right, so that many
    at the same moment do not pass more than one after the other."""

    def __init__(self, limiter: RateLimiter, counted: tuple[Counted, ...]) -> None:
        self._limiter = limiter
        self._counted = counted

    def spend(self) -> None:
        for limit, who in self._counted:
            wait = self._limiter.wait_for(limit, who)
            if wait is not None:
                raise too_many_tries(wait)

    def after_a_wrong_one(self) -> int:
        """How many are left. Raises when that was the last."""
        self._limiter.wait_for(WRONG_OVERALL, EVERYBODY)
        waits = [self._limiter.wait_left(limit, who) for limit, who in self._counted]
        longest = max((wait for wait in waits if wait is not None), default=None)
        if longest is not None:
            raise too_many_tries(longest)
        return min(self._limiter.left(limit, who) for limit, who in self._counted)


class WayInThrottle:
    def __init__(self, limiter: RateLimiter, neighbourhood: str) -> None:
        self._limiter = limiter
        self._neighbourhood = neighbourhood

    def arrive(self) -> None:
        """Counts a visitor before anything they sent is looked at."""
        wait = self._limiter.wait_left(WRONG_OVERALL, EVERYBODY)
        wait = wait or self._limiter.wait_for(TRIES_PER_ADDRESS, self._neighbourhood)
        if wait is not None:
            raise too_many_tries(wait)

    def on(self, number: Secret) -> Tries:
        typed = number.reveal()
        place = f"{typed}\0{self._neighbourhood}"
        return self._tries((TRIES_FROM_ONE_PLACE, place), (TRIES_PER_NUMBER, typed))

    def by_first_opener(self, number: Secret) -> Tries:
        return self._tries(*((limit, number.reveal()) for limit in OPENER_TRIES))

    def link_made(self, number: Secret) -> None:
        self._tries((LINKS_PER_PARCEL, number.reveal())).spend()

    def _tries(self, *counted: Counted) -> Tries:
        return Tries(self._limiter, counted)
