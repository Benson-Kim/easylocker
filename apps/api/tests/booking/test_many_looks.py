"""One person cannot copy every recipient. Their colleagues hear of it before they are stopped."""

from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal

from app.features.identity.domain.notices import Notice
from app.shared.rate_limits import LocalRateLimiter

TOO_MANY = (429, "too_many_parcels")


@pytest.fixture
def desk(trip):
    """20 looks tell the others, 50 are the most."""
    trip.market.set("staff.looks_told_after", 20)
    trip.market.set("staff.looks_at_most", 50)
    trip.market.service.app.state.rate_limiter = LocalRateLimiter(trip.clock)
    return trip


def look(person, times):
    """At different parcels, whether or not they exist."""
    return [person.get(f"/parcels/{uuid4()}").status_code for _ in range(times)]


def notices(trip, person=None):
    page = done((person or trip.market.operations).get("/staff-notices?seen=false"))
    return [item for item in page["items"] if item["kind"] == "many_parcels"]


def test_the_others_are_told_long_before_anything_is_refused(desk) -> None:
    support = desk.support()
    assert set(look(support, 20)) == {404}
    assert notices(desk) == []

    assert set(look(support, 30)) == {404}
    [notice] = notices(desk)
    assert notice["person_name"] == "New Person"

    refused = support.get(f"/parcels/{uuid4()}")
    assert refusal(refused) == TOO_MANY
    assert int(refused.headers["Retry-After"]) == 3600
    assert refusal(support.get("/parcels?search=0712345678")) == TOO_MANY
    assert refusal(support.get("/pay-on-delivery")) == TOO_MANY
    assert len(notices(desk)) == 1

    desk.clock.advance(timedelta(hours=1))
    assert set(look(support, 1)) == {404}


def test_who_helps_a_caller_goes_on_with_what_is_open(desk) -> None:
    parcel, support = desk.book(), desk.support()
    paths = (f"/parcels/{parcel}", f"/parcels/{parcel}/access-grants")
    done(support.get(paths[0]))
    look(support, 50)
    assert look(support, 1) == [429]
    for path in paths * 5:
        assert support.get(path).status_code == 200


def test_one_parcel_over_and_over_counts_in_the_end(desk) -> None:
    parcel, support = desk.book(), desk.support()
    answers = [support.get(f"/parcels/{parcel}").status_code for _ in range(90)]
    assert answers.count(200) == 80
    assert answers[-10:] == [429] * 10


def test_it_is_one_count_for_a_person_with_two_sign_ins(desk) -> None:
    support = desk.support()
    other = desk.market.service.sign_in_again(support)
    look(support, 25), look(other, 25)
    assert look(support, 1) == look(other, 1) == [429]
    assert look(desk.support(), 1) == [404]


def test_the_message_and_the_page_reach_somebody_else(desk) -> None:
    operations, service = desk.market.operations, desk.market.service
    look(operations, 21)
    assert notices(desk, operations) == []
    [notice] = notices(desk, desk.market.admin)
    path = f"/staff-notices/{notice['id']}/seen"
    assert refusal(operations.send("POST", path, {"version": 1})) == (403, "about_yourself")
    done(desk.market.admin.send("POST", path, {"version": 1}))

    service.deliver_codes()
    told = {phone for phone, kind in service.phone.notices if kind is Notice.MANY_PARCELS}
    assert desk.market.admin.phone in told
    assert operations.phone not in told


def test_a_seller_is_not_counted(desk) -> None:
    assert set(look(desk.seller, 60)) == {404}
    assert notices(desk) == []


def test_two_people_change_these_numbers(desk) -> None:
    body = {"version": 1, "value": 9000}
    alone = desk.market.operations.send("PUT", "/settings/staff.looks_at_most", body)
    assert refusal(alone) == (409, "second_person_needed")
