from datetime import timedelta
from uuid import UUID

from app.features.parcels.ports import SellerRules
from app.shared.errors import TooManyRequests
from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.request_context import Actor


def bookings_per_person(rules: SellerRules) -> Limit:
    count = rules.bookings_per_person_per_minute
    return Limit("parcels.bookings.person", count, timedelta(minutes=1))


def bookings_per_seller(rules: SellerRules) -> Limit:
    count = rules.bookings_per_seller_per_minute
    return Limit("parcels.bookings.seller", count, timedelta(minutes=1))


def prepay_refusals(rules: SellerRules) -> Limit:
    return Limit("parcels.prepay_refusals.seller", rules.prepay_refusals_per_day, timedelta(days=1))


class BookingThrottle:
    """Being told that a recipient must pay first says something about that phone number. A
    seller hears it a few times a day. After that every pay-on-delivery booking of theirs gets
    the same answer, before the number is looked up, so the answer says nothing any more.
    Bookings sent at the same moment can pass the check together, as many as the limits on
    bookings let through."""

    def __init__(self, limiter: RateLimiter) -> None:
        self._limiter = limiter

    def booking(self, actor: Actor, rules: SellerRules) -> None:
        """Before a transaction opens. The person goes first, so that someone who is refused
        cannot use up their colleagues' bookings."""
        count_attempt(self._limiter, bookings_per_person(rules), str(actor.id))
        count_attempt(self._limiter, bookings_per_seller(rules), str(actor.organisation_id))

    def standing_lookup(self, seller_id: UUID, rules: SellerRules) -> None:
        self._pause(self._limiter.wait_left(prepay_refusals(rules), str(seller_id)))

    def prepay_refusal(self, seller_id: UUID, rules: SellerRules) -> None:
        self._pause(self._limiter.wait_for(prepay_refusals(rules), str(seller_id)))

    def _pause(self, wait: timedelta | None) -> None:
        if wait is not None:
            raise TooManyRequests(
                wait,
                "Pay-on-delivery is paused for your organisation. Book without it, or try later.",
                code="pay_on_delivery_paused",
            )
