"""What riders and shops are sent: a colleague's code, a phone on hold, new terms."""

import json
from datetime import timedelta

import pytest
from devdb.identity import done
from devdb.places import terms_of
from devdb.post import Post

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import Refused


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    trip.market.set("messages.support_phone", "0712 000 999")
    return post


def sent_to(post, person) -> list[str]:
    return post.to(person.phone[-9:])


@pytest.fixture
def asked(trip, post):
    """A colleague was asked to take two parcels over, and nothing else is in the lists."""
    colleague = trip.road.rider()
    parcels = [trip.collected(trip.book()) for _ in range(2)]
    trip.road.work()
    post.clear()
    done(trip.rider.hand_on(colleague, *parcels))
    return colleague, parcels


def test_a_colleague_gets_one_message_for_all_parcels(trip, post, asked, query) -> None:
    colleague, _ = asked
    post.work()
    [text] = sent_to(post, colleague.person)
    code = trip.road.inbox.messages[-1].code.reveal()
    assert (code in text, "colleague: 2." in text) == (True, True)
    assert query("SELECT status, text FROM message WHERE kind = 'code_for_hand_on'") == [
        ("accepted", None)
    ]
    assert code not in json.dumps(post.rows(trip.support()))


def test_a_code_for_a_colleague_that_is_over_is_not_sent(trip, post, asked, query) -> None:
    colleague, _ = asked
    post.one.always = post.two.always = Refused(Failure.UNREACHABLE)
    post.work()
    post.one.always = post.two.always = None
    post.after(days=2)
    assert sent_to(post, colleague.person) == []
    assert query("SELECT status, unsent FROM message WHERE kind = 'code_for_hand_on'") == [
        ("withdrawn", "not_needed")
    ]


def test_a_rider_hears_that_their_phone_is_on_hold(trip, post) -> None:
    done(trip.road.hold(trip.rider))
    post.work()
    [text] = sent_to(post, trip.rider.person)
    assert "on hold" in text
    assert text.endswith("0712000999")


def test_a_shop_hears_of_new_terms_but_not_at_night(trip, post, query) -> None:
    market = trip.market
    keeper = market.seller("Duka la Kona")
    host = keeper.organisation_id
    path = f"/locations/{market.place(host_organisation_id=host)}/terms"
    query(
        f"WITH moved AS (UPDATE organisation SET kind = 'point_host'"  # noqa: S608
        f" WHERE id = '{host}' RETURNING id)"
        " UPDATE organisation_member SET organisation_kind = 'point_host',"
        " role_id = (SELECT id FROM role WHERE key = 'point_staff')"
        " WHERE organisation_id = (SELECT id FROM moved) RETURNING id"
    )
    now = market.service.clock.now()
    trip.clock.advance(now.replace(hour=20) + timedelta(days=1) - now)
    trip.sign_staff_in()
    start = trip.clock.now().date() + timedelta(days=40)
    version = done(market.operations.get(path))["version"]
    body = terms_of(version, commission="10.00") | {"effective_from": start.isoformat()}
    proposed = done(market.operations.send("PUT", path, body))
    second = market.service.join(market.admin, "operations")
    done(second.send("POST", f"{path}/approve", {"version": proposed["version"]}))

    post.work()
    assert sent_to(post, keeper) == []
    post.after(hours=12)
    [text] = sent_to(post, keeper)
    assert "what your shop is paid" in text
