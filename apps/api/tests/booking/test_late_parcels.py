"""People hear from us first that a parcel is late, once for each new day."""

from datetime import datetime, timedelta, timezone

import pytest
from devdb.clock import FrozenClock
from devdb.identity import done
from devdb.post import Post

BUYER = "5678"
MONDAY_NOON = datetime(2030, 1, 14, 9, 0, tzinfo=timezone.utc)


@pytest.fixture
def clock():
    return FrozenClock(MONDAY_NOON)


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def on_the_way(trip, post) -> str:
    """Left its seller on Monday, so it is expected on Tuesday."""
    parcel = trip.at_hub(trip.book())
    post.arrive()
    post.clear()
    return parcel


def until(trip, day: int, hour: int) -> None:
    """By the clock on a wall in Nairobi."""
    target = datetime(2030, 1, day, hour, 0, tzinfo=timezone.utc) - timedelta(hours=3)
    trip.clock.advance(target - trip.clock.now())


def late(post) -> list[str]:
    post.run("announce_late")
    texts = [message.text for message in post.taken]
    post.arrive()
    post.clear()
    return texts


def test_both_sides_hear_it_with_a_new_day_that_is_not_promised(trip, post, on_the_way) -> None:
    until(trip, 15, 14)
    assert late(post) == []
    until(trip, 15, 15)
    to_buyer, to_seller = sorted(late(post), reverse=True)
    number = trip_number(trip, on_the_way)
    for text in (to_buyer, to_seller):
        assert number in text
        assert "Wed 16 Jan, but cannot promise" in text
        assert "http" not in text
    assert to_buyer.startswith("Mama Mboga: sorry")
    assert to_seller.startswith("EasyLocker: sorry")


def trip_number(trip, parcel) -> str:
    trip.sign_staff_in()
    number: str = trip.road.parcel(parcel)["tracking_number"]
    return number[-5:]


def test_twice_in_a_day_is_once(trip, post, on_the_way) -> None:
    until(trip, 15, 15)
    assert len(late(post)) == 2
    for hour in (16, 18, 19):
        until(trip, 15, hour)
        assert late(post) == []
    until(trip, 16, 14)
    assert late(post) == []
    until(trip, 16, 15)
    assert all("Thu 17 Jan" in text for text in late(post))


def test_after_three_days_only_people_call(trip, post, on_the_way) -> None:
    told = []
    for day in range(15, 24):
        until(trip, day, 16)
        told.append(len(late(post)))
    assert told == [2, 2, 2, 0, 0, 0, 0, 0, 0]


def test_a_parcel_that_came_before_the_message_left_is_not_called_late(
    trip, post, on_the_way, query
) -> None:
    until(trip, 15, 15)
    post.jobs["announce_late"].run(trip.market.service.kernel.transactions, trip.clock)
    trip.sign_staff_in()
    trip.shop.take(on_the_way, trip.hub_desk.holder)
    trip.hub_desk.give(on_the_way, trip.shop.holder)
    trip.shop.sync()
    trip.hub_desk.sync()
    assert trip.road.status(on_the_way) == "AT_POINT"
    post.work()
    [text] = [message.text for message in post.taken if message.to.endswith(BUYER)]
    assert "late" not in text
    assert "Code" in text
    assert query("SELECT DISTINCT status FROM message WHERE kind = 'late'") == [("withdrawn",)]


def test_a_buyer_and_a_seller_with_many_get_one_message_each(trip, post) -> None:
    trip.market.set("sellers.parcels_per_day", 50)
    parcels = [trip.at_hub(trip.book()) for _ in range(5)]
    post.arrive()
    post.clear()
    until(trip, 15, 15)
    texts = late(post)
    assert len(texts) == 2
    assert all("5 " in text and "+2" in text for text in texts)
    support = trip_support(trip)
    for parcel in parcels:
        kinds = [item["kind"] for item in post.rows(support, f"/parcels/{parcel}/messages")]
        assert "late" in kinds


def trip_support(trip):
    trip.sign_staff_in()
    return trip.support()


def test_late_in_the_evening_waits_for_the_morning_and_says_a_day_that_can_still_be(
    trip, post, on_the_way
) -> None:
    until(trip, 15, 23)
    assert late(post) == []
    until(trip, 16, 8)
    post.work()
    texts = [message.text for message in post.taken]
    assert len(texts) == 2
    assert all("Wed 16 Jan" in text for text in texts)


def test_a_closed_day_is_nobodys_late_day(trip, post, on_the_way) -> None:
    trip.sign_staff_in()
    trip.market.set("messages.closed_days", "01-15")
    until(trip, 15, 16)
    assert late(post) == []
    until(trip, 16, 15)
    assert all("Thu 17 Jan" in text for text in late(post))


def test_a_cancelled_or_returning_parcel_is_not_called_late(trip, post, on_the_way) -> None:
    trip.sign_staff_in()
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    trip.close(trip.point)
    done(trip.ask_back(on_the_way))
    until(trip, 15, 15)
    assert not [text for text in late(post) if "late" in text]


def test_the_last_day_is_announced_once_and_again_when_it_moves(trip, post, on_the_way) -> None:
    trip.shop.take(on_the_way, trip.hub_desk.holder)
    trip.hub_desk.give(on_the_way, trip.shop.holder)
    trip.shop.sync()
    trip.hub_desk.sync()
    trip.road.work()
    post.arrive()
    post.clear()
    assert post.run("announce_last_days") == 0
    until(trip, 15, 14)
    assert post.run("announce_last_days") == 1
    assert post.run("announce_last_days") == 0
    [text] = [message.text for message in post.taken]
    assert "Collect it by Wed 16 Jan" in text
