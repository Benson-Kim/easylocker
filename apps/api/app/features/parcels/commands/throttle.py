from datetime import timedelta
from uuid import UUID

from app.shared.errors import TooManyRequests
from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.request_context import Actor

BOOKINGS_PER_PERSON = Limit("parcels.bookings.person", 30, timedelta(minutes=1))
BOOKINGS_PER_SELLER = Limit("parcels.bookings.seller", 120, timedelta(minutes=1))
PREPAY_REFUSALS_PER_SELLER = Limit("parcels.prepay_refusals.seller", 5, timedelta(days=1))


class BookingThrottle:
    """Being told that a recipient must pay first says something about that phone number. A
    seller hears it a few times a day. After that every pay-on-delivery booking of theirs gets
    the same answer, before the number is looked up, so the answer says nothing any more.
    Bookings sent at the same moment can pass the check together, as many as the limits on
    bookings let through."""

    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def booking(self, actor: Actor) -> None:
        """Before a transaction opens. The person goes first, so that someone who is refused
        cannot use up their colleagues' bookings."""
        count_attempt(self._limiter, BOOKINGS_PER_PERSON, str(actor.id))
        count_attempt(self._limiter, BOOKINGS_PER_SELLER, str(actor.organisation_id))

    def standing_lookup(self, seller_id: UUID) -> None:
        self._pause(self._limiter.wait_left(PREPAY_REFUSALS_PER_SELLER, str(seller_id)))

    def prepay_refusal(self, seller_id: UUID) -> None:
        self._pause(self._limiter.wait_for(PREPAY_REFUSALS_PER_SELLER, str(seller_id)))

    def _pause(self, wait: timedelta | None) -> None:
        if wait is not None:
            raise TooManyRequests(
                wait,
                "Pay-on-delivery is paused for your organisation. Book without it, or try later.",
                code="pay_on_delivery_paused",
            )
