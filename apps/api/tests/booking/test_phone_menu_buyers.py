"""What a buyer with a basic phone can do about a parcel."""

from datetime import datetime, timedelta

import pytest
from devdb.phone_menu import PhoneMenu
from devdb.post import Post

from app.features.messages.domain.wording import septets

BUYER = "+254712345678"
GIVEN = "SELECT count(*) FROM audit_entry WHERE action = 'parcel.more_time_given'"


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def menu(trip, post) -> PhoneMenu:
    return PhoneMenu(trip.market.service)


@pytest.fixture
def buyer(menu):
    return menu.phone(BUYER)


def item(call, words: str) -> str:
    return next(line.split()[0] for line in call.screen.splitlines() if words in line)


def last_day(trip, parcel) -> datetime:
    trip.sign_staff_in()
    shown = trip.road.parcel(parcel)["pickup_deadline"]
    return datetime.fromisoformat(shown.replace("Z", "+00:00"))


def ends(trip, parcel) -> str:
    return trip.road.parcel(parcel)["tracking_number"][-5:]


def test_more_time_in_two_steps_and_an_sms_that_says_so(trip, post, buyer, query) -> None:
    parcel = trip.at_point(trip.book())
    before = last_day(trip, parcel)
    call = buyer.dial()
    offer = call.type(item(call, "More time"))
    assert f"Parcel {ends(trip, parcel)}, Mama Mboga" in offer
    assert "New last day" in offer
    assert "costs nothing" in offer
    assert septets(offer) <= 160
    assert last_day(trip, parcel) == before

    assert "Done" in call.type("1")
    assert not call.goes_on
    assert last_day(trip, parcel) > before
    post.work()
    assert [text for text in post.to("5678") if "new last day" in text]
    assert query(GIVEN) == [(1,)]


def test_a_repeat_and_a_second_call_from_the_same_screen_add_nothing(trip, buyer, query) -> None:
    trip.at_point(trip.book())
    one, two = buyer.dial(), buyer.dial()
    for call in (one, two):
        call.type(item(call, "More time"))
    one.type_without_answer("1")
    first = one.send()
    assert two.type("1") == first
    assert query(GIVEN) == [(1,)]


def test_several_parcels_are_told_apart(trip, buyer) -> None:
    first, second = trip.at_point(trip.book()), trip.at_point(trip.book())
    before = last_day(trip, first), last_day(trip, second)
    call = buyer.dial()
    listed = call.type(item(call, "More time"))
    assert "Mama Mboga" in listed
    call.type(item(call, ends(trip, first)))
    call.type("1")
    assert last_day(trip, first) > before[0]
    assert last_day(trip, second) == before[1]


def test_each_reason_against_more_time_has_words_of_its_own(trip, buyer) -> None:
    trip.at_point(trip.book())
    for _ in range(2):
        call = buyer.dial()
        call.type(item(call, "More time"))
        call.type("1")
    call = buyer.dial()
    assert "as often as we can" in call.type(item(call, "More time"))
    assert not call.goes_on


def test_nothing_waits_for_this_phone(trip, menu, buyer) -> None:
    trip.at_hub(trip.book())
    call = buyer.dial()
    assert "No parcel waits" in call.type(item(call, "More time"))
    trip.at_point(trip.book())
    stranger = menu.phone("+254799000111").dial()
    assert "No parcel waits" in stranger.type(item(stranger, "More time"))


def test_a_phone_that_was_corrected_in_the_middle_of_a_call_changes_nothing(
    trip, buyer, query, database
) -> None:
    trip.at_point(trip.book())
    call = buyer.dial()
    call.type(item(call, "More time"))
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE parcel SET recipient_phone = '+254799000111'")
    assert "already" in call.type("1")
    assert query(GIVEN) == [(0,)]


def test_the_next_owner_of_a_number_does_not_find_the_parcels_of_the_last_one(
    trip, buyer, query
) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.inbox.codes(parcel, "handover")[-1])
    trip.shop.sync()
    assert query("SELECT status FROM parcel") == [("DELIVERED",)]
    trip.clock.advance(timedelta(days=61))
    call = buyer.dial()
    assert "sent nothing" in call.type(item(call, "real"))
