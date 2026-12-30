from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.clock import FrozenClock
from fastapi.testclient import TestClient

from app.features.parcels.commands.throttle import (
    BookingThrottle,
    bookings_per_person,
    bookings_per_seller,
    prepay_refusals,
)
from app.features.parcels.fakes import FakeRules
from app.shared.errors import TooManyRequests
from app.shared.rate_limits import LocalRateLimiter
from app.shared.request_context import Actor

RULES = FakeRules().rules
BOOKINGS_PER_PERSON = bookings_per_person(RULES)
BOOKINGS_PER_SELLER = bookings_per_seller(RULES)
PREPAY_REFUSALS_PER_SELLER = prepay_refusals(RULES)
FLAGGED = {"number": "0799999999", "confirmation": "0799999999"}


@pytest.fixture
def limited(api, clock, client: TestClient) -> None:
    api.state.rate_limiter = LocalRateLimiter(clock)


def flagged(seller, **changes):
    seller.fakes.standings.flagged.add("+254799999999")
    recipient = {"name": "Achieng", "phone": FLAGGED}
    body = seller.booking(recipient=recipient, pay_on_delivery="100", **changes)
    return seller.send("POST", "/parcels", body)


def code(response) -> str:
    return "booked" if response.is_success else response.json()["error"]["code"]


def test_a_seller_cannot_probe_which_numbers_are_flagged(
    limited, seller, rival, clock: FrozenClock
) -> None:
    for _ in range(PREPAY_REFUSALS_PER_SELLER.count):
        assert code(flagged(seller)) == "recipient_must_prepay"

    refused = flagged(seller)
    clean = seller.send("POST", "/parcels", seller.booking(pay_on_delivery="100"))

    assert code(refused) == code(clean) == "pay_on_delivery_paused"
    assert (refused.status_code, clean.status_code) == (429, 429)
    assert refused.headers["Retry-After"] == clean.headers["Retry-After"]
    assert code(seller.send("POST", "/parcels", seller.booking())) == "booked"
    colleague = seller.colleague("seller_staff")
    assert code(flagged(colleague)) == "pay_on_delivery_paused"
    assert code(flagged(rival)) == "recipient_must_prepay"
    clock.advance(timedelta(days=1))
    assert code(flagged(seller)) == "recipient_must_prepay"


def test_a_booking_made_before_the_pause_still_answers_its_repeat(limited, seller) -> None:
    body = seller.booking(pay_on_delivery="100")
    first = seller.send("POST", "/parcels", body, key="k" * 20)
    for _ in range(PREPAY_REFUSALS_PER_SELLER.count):
        flagged(seller)

    assert seller.send("POST", "/parcels", body, key="k" * 20).json() == first.json()


def test_bookings_are_limited_for_each_person_and_then_wait(limited, seller, rival, clock) -> None:
    for _ in range(BOOKINGS_PER_PERSON.count):
        seller.send("POST", "/parcels", seller.booking(accepts_prohibited_items_rule=False))

    refused = seller.send("POST", "/parcels", seller.booking())

    assert (refused.status_code, code(refused)) == (429, "too_many_requests")
    assert code(rival.send("POST", "/parcels", rival.booking())) == "booked"
    clock.advance(BOOKINGS_PER_PERSON.per)
    assert code(seller.send("POST", "/parcels", seller.booking())) == "booked"


def test_a_sellers_people_share_a_limit(clock) -> None:
    throttle = BookingThrottle(LocalRateLimiter(clock))
    seller = uuid4()
    for _ in range(BOOKINGS_PER_SELLER.count):
        throttle.booking(Actor.person(uuid4(), seller), RULES)
    with pytest.raises(TooManyRequests):
        throttle.booking(Actor.person(uuid4(), seller), RULES)
