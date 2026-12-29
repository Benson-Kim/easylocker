"""What makes staff look at the menu. The gateway signs nothing, so somebody who learned the secret
looks like many people who call."""

from datetime import timedelta

from app.features.identity.wiring import tell_staff_of_the_phone_menu
from app.shared.limits import Limit, RateLimiter
from app.shared.uow import UnitOfWork

EVERYBODY = "everybody"
MANY_CALLS = Limit("ussd.many_calls", 1200, timedelta(minutes=10))
MANY_ANSWERS = Limit("ussd.many_answers", 30, timedelta(hours=1))
"""Refusals and answers about a payment by everybody together."""
TOLD = Limit("ussd.told", 1, timedelta(hours=1))


def count_for_staff(uow: UnitOfWork, limiter: RateLimiter, limit: Limit) -> None:
    """Closes nothing: then a few forged calls could take the menu from everybody."""
    is_unusual = limiter.wait_for(limit, EVERYBODY) is not None
    if is_unusual and limiter.wait_for(TOLD, EVERYBODY) is None:
        tell_staff_of_the_phone_menu(uow)
