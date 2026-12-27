from datetime import timedelta
from uuid import UUID

from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.request_context import Actor

SENDS_PER_PERSON = Limit("access_grants.sends.person", 30, timedelta(hours=1))
SENDS_PER_PARCEL = Limit("access_grants.sends.parcel", 5, timedelta(hours=1))


HAND_ONS_PER_PHONE = Limit("access_grants.hand_ons.device", 10, timedelta(hours=1))


class SendingThrottle:
    """Every message costs money and can annoy someone, so sending again is limited for the one
    who asks and for the parcel. The person goes first: someone who is refused cannot use up the
    parcel's share."""

    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def count_hand_on(self, device_id: UUID) -> None:
        """Also for a number that is no colleague's, so nobody can try out numbers."""
        count_attempt(self._limiter, HAND_ONS_PER_PHONE, str(device_id))

    def count(self, actor: Actor, parcel_id: UUID) -> None:
        count_attempt(self._limiter, SENDS_PER_PERSON, str(actor.id))
        count_attempt(self._limiter, SENDS_PER_PARCEL, str(parcel_id))
