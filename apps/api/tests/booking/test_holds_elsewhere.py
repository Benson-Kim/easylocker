"""Pages, messages and late lists know of a hold too, and none of them says why."""

from datetime import datetime, timedelta, timezone

import pytest
from devdb.clock import FrozenClock
from devdb.identity import done, refusal

ON_HOLD = (409, "parcel_on_hold")


@pytest.fixture
def clock():
    return FrozenClock(datetime(2030, 1, 14, 9, 0, tzinfo=timezone.utc))


def hold(trip, parcel):
    body = {"scope": "parcel", "subject_id": parcel, "grounds": "drugs", "note": "A smell"}
    trip.sign_staff_in()
    done(trip.support().send("POST", "/holds", body))


def test_the_page_gives_neither_time_nor_code_and_asks_for_no_money(trip, post, buyer) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="1500.00"))
    post.arrive()
    opened = buyer(parcel)
    last_day = done(opened.send("GET", "/more-time"))["last_day"]
    assert done(opened.send("GET", "/payment"))["when"] == "now"
    hold(trip, parcel)
    for _ in range(2):
        assert refusal(opened.send("POST", "/more-time", {"last_day": last_day})) == ON_HOLD
        assert refusal(opened.send("POST", "/code", {})) == ON_HOLD
    assert done(opened.send("GET", "/payment"))["when"] == "not_yet"
    page = opened.send("GET", "/parcel").text
    for word in ("hold", "drugs", "smell"):
        assert word not in page.lower()


def test_only_the_parcel_that_is_not_on_hold_is_said_to_be_late(trip, post) -> None:
    held, other = trip.at_hub(trip.book()), trip.at_hub(trip.book())
    post.arrive()
    post.clear()
    hold(trip, held)
    trip.clock.advance(timedelta(days=1, hours=6))
    post.run("announce_late")
    said = " ".join(message.text for message in post.taken)
    assert number(trip, other) in said
    assert number(trip, held) not in said


def number(trip, parcel) -> str:
    trip.sign_staff_in()
    whole: str = trip.road.parcel(parcel)["tracking_number"]
    return whole[-5:]
