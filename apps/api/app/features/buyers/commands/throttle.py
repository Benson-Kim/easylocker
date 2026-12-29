from uuid import UUID

from app.features.buyers.commands.refusals import asked_too_often, too_many_tries
from app.features.buyers.domain.code_state import UsedUp
from app.features.buyers.domain.limits import (
    CODES_AGAIN,
    FLOOD_FROM,
    FLOOD_TOLD,
    LINKS_PER_PARCEL,
    ONE_LOOK,
    OPENER_TRIES,
    REQUESTS,
    TRIES_FROM_ONE_PLACE,
    TRIES_PER_NUMBER,
    WRONG_FROM_AN_ADDRESS,
    WRONG_IN_A_FLOOD,
)
from app.shared.errors import TooManyRequests
from app.shared.limits import Limit, RateLimiter
from app.shared.secret import Secret

EVERYBODY = "everybody"
Counted = tuple[Limit, str]


class Tries:
    """The tries on one number. Each is counted before anybody looks whether it is right, so that
    many at the same moment do not pass more than one after the other, and given back when it was.
    """

    def __init__(self, limiter: RateLimiter, *counted: Counted) -> None:
        self._limiter = limiter
        self._counted = list(counted)

    def spend(self) -> None:
        for limit, who in self._counted:
            wait = self._limiter.wait_for(limit, who)
            if wait is not None:
                raise too_many_tries(wait)

    def was_right(self) -> None:
        for limit, who in self._counted:
            self._limiter.give_back(limit, who)

    def was_wrong(self) -> int | TooManyRequests:
        """How many are left, or the refusal when that was the last."""
        self._limiter.wait_for(FLOOD_FROM, EVERYBODY)
        waits = [self._limiter.wait_left(limit, who) for limit, who in self._counted]
        longest = max((wait for wait in waits if wait is not None), default=None)
        if longest is not None:
            return too_many_tries(longest)
        return min(self._limiter.left(limit, who) for limit, who in self._counted)


class StrangersTries(Tries):
    """Counted for the address too. One that is used up still has one look at each number."""

    def __init__(
        self, limiter: RateLimiter, of_address: Counted, one_look: Counted, *counted: Counted
    ) -> None:
        super().__init__(limiter, *counted)
        self._of_address = of_address
        self._one_look = one_look

    def spend(self) -> None:
        is_used_up = self._limiter.wait_for(*self._of_address) is not None
        if is_used_up:
            self._counted.insert(0, self._one_look)
        super().spend()
        if not is_used_up:
            self._counted.append(self._of_address)


class CodeThrottle:
    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def count(self, parcel_id: UUID) -> None:
        for limit in CODES_AGAIN:
            wait = self._limiter.wait_for(limit, str(parcel_id))
            if wait is not None:
                raise asked_too_often(wait)

    def used_up(self, parcel_id: UUID) -> UsedUp | None:
        """The limit that keeps the next one waiting longest."""
        waits = [
            UsedUp(limit.count, limit.per, wait)
            for limit in CODES_AGAIN
            if (wait := self._limiter.wait_left(limit, str(parcel_id))) is not None
        ]
        return max(waits, key=lambda found: found.wait, default=None)


class WayInThrottle:
    def __init__(self, limiter: RateLimiter, neighbourhood: str) -> None:
        self._limiter = limiter
        self._neighbourhood = neighbourhood

    def arrive(self) -> None:
        """Counts a visitor before anything they sent is looked at."""
        wait = self._limiter.wait_for(REQUESTS, self._neighbourhood)
        if wait is not None:
            raise too_many_tries(wait)

    def on(self, number: Secret) -> Tries:
        typed = number.reveal()
        place = f"{typed}\0{self._neighbourhood}"
        per_address = WRONG_IN_A_FLOOD if self._is_flooded() else WRONG_FROM_AN_ADDRESS
        return StrangersTries(
            self._limiter,
            (per_address, self._neighbourhood),
            (ONE_LOOK, place),
            *((limit, place) for limit in TRIES_FROM_ONE_PLACE),
            (TRIES_PER_NUMBER, typed),
        )

    def by_first_opener(self, number: Secret) -> Tries:
        return Tries(self._limiter, *((limit, number.reveal()) for limit in OPENER_TRIES))

    def link_made(self, number: Secret) -> None:
        Tries(self._limiter, (LINKS_PER_PARCEL, number.reveal())).spend()

    def is_time_to_tell_staff(self) -> bool:
        return self._is_flooded() and self._limiter.wait_for(FLOOD_TOLD, EVERYBODY) is None

    def _is_flooded(self) -> bool:
        return self._limiter.wait_left(FLOOD_FROM, EVERYBODY) is not None
