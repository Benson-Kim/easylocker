from app.features.identity.domain.limits import (
    CODE_REQUESTS_CLOSE_TOGETHER,
    CODE_REQUESTS_PER_ACCOUNT,
    CODE_REQUESTS_PER_ADDRESS,
    CODES_TRIED_PER_ACCOUNT,
    PASSWORDS_PER_ACCOUNT,
    SIGN_INS_PER_ADDRESS,
    Limit,
)
from app.features.identity.ports import RateLimiter
from app.shared.errors import TooManyRequests


class SignInThrottle:
    """Counts attempts before a transaction opens. An account is counted by what was typed,
    whether or not it exists, so a refusal says nothing about it. The address goes first: an
    address that is refused cannot use up someone else's attempts."""

    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def password(self, email: str, neighbourhood: str) -> None:
        self._count(SIGN_INS_PER_ADDRESS, neighbourhood)
        self._count(PASSWORDS_PER_ACCOUNT, email)

    def code(self, phone: str, neighbourhood: str) -> None:
        self._count(SIGN_INS_PER_ADDRESS, neighbourhood)
        self._count(CODES_TRIED_PER_ACCOUNT, phone)

    def code_request(self, phone: str, neighbourhood: str) -> None:
        self._count(CODE_REQUESTS_PER_ADDRESS, neighbourhood)
        self._count(CODE_REQUESTS_CLOSE_TOGETHER, phone)
        self._count(CODE_REQUESTS_PER_ACCOUNT, phone)

    def _count(self, limit: Limit, who: str) -> None:
        wait = self._limiter.wait_for(limit, who)
        if wait is not None:
            raise TooManyRequests(wait)
