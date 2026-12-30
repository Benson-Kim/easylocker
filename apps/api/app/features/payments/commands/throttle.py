from datetime import timedelta
from uuid import UUID

from app.shared.errors import TooManyRequests
from app.shared.limits import Limit, RateLimiter
from app.shared.secret import Secret

PER_PHONE = (
    Limit("payments.prompts.phone", 5, timedelta(minutes=10)),
    Limit("payments.prompts.phone.day", 20, timedelta(days=1)),
)
"""Whoever pays may be somebody else than whoever asks. So nobody can use us to ring the phone of a
stranger all day."""
PER_SELLER = Limit("payments.prompts.seller", 60, timedelta(hours=1))


class PromptThrottle:
    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def count(self, seller_id: UUID, phone: Secret) -> None:
        counted = [(PER_SELLER, str(seller_id)), *((limit, phone.reveal()) for limit in PER_PHONE)]
        for limit, who in counted:
            wait = self._limiter.wait_for(limit, who)
            if wait is not None:
                raise TooManyRequests(
                    wait, "Too many payment requests. Wait a little.", code="asked_too_often"
                )
