from app.features.identity.domain.limits import (
    CODE_REQUESTS_FROM_NEW_PLACES,
    CODE_REQUESTS_FROM_ONE_PLACE,
    CODE_REQUESTS_PER_ADDRESS,
    CODES_TRIED_FROM_ONE_PLACE,
    PASSWORD_CHANGES_PER_PERSON,
    PASSWORDS_FROM_NEW_PLACES,
    PASSWORDS_FROM_ONE_PLACE,
    SIGN_INS_PER_ADDRESS,
    Limit,
)
from app.features.identity.ports import RateLimiter, SignInLookups
from app.shared.errors import TooManyRequests


class Quota:
    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def spend(self, who: str, *limits: Limit) -> None:
        for limit in limits:
            wait = self._limiter.wait_for(limit, who)
            if wait is not None:
                raise TooManyRequests(wait)

    def spend_if_left(self, who: str, *limits: Limit) -> bool:
        return all(self._limiter.wait_for(limit, who) is None for limit in limits)


class SignInThrottle:
    """Counts attempts before a transaction opens. An account is counted by what was typed,
    whether or not it exists, so a refusal says nothing about it.

    The address goes first, then the account at that address, then the account over all addresses
    that are new to it. Whoever is refused by one cannot use up the next, and a place the account
    signed in from before is not held back by what strangers do elsewhere."""

    def __init__(self, quota: Quota, lookups: SignInLookups) -> None:
        self._quota = quota
        self._lookups = lookups

    def password(self, email: str, neighbourhood: str) -> None:
        self._quota.spend(neighbourhood, SIGN_INS_PER_ADDRESS)
        self._quota.spend(_place(email, neighbourhood), *PASSWORDS_FROM_ONE_PLACE)
        if not self._lookups.signed_in_before(email, neighbourhood):
            self._quota.spend(email, PASSWORDS_FROM_NEW_PLACES)

    def code(self, phone: str, neighbourhood: str) -> bool:
        """Whether the account signed in from here before."""
        self._quota.spend(neighbourhood, SIGN_INS_PER_ADDRESS)
        self._quota.spend(_place(phone, neighbourhood), *CODES_TRIED_FROM_ONE_PLACE)
        return self._lookups.signed_in_before(phone, neighbourhood)

    def code_request(self, phone: str, neighbourhood: str) -> None:
        self._quota.spend(neighbourhood, CODE_REQUESTS_PER_ADDRESS)
        self._quota.spend(_place(phone, neighbourhood), *CODE_REQUESTS_FROM_ONE_PLACE)
        if not self._lookups.signed_in_before(phone, neighbourhood):
            self._quota.spend(phone, CODE_REQUESTS_FROM_NEW_PLACES)

    def password_change(self, person: str) -> None:
        self._quota.spend(person, PASSWORD_CHANGES_PER_PERSON)


def _place(contact: str, neighbourhood: str) -> str:
    return f"{contact}\0{neighbourhood}"
