"""Who says which rider carries a parcel next."""

from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal
from devdb.places import rule


@pytest.fixture
def free(market):
    """Nothing collects a platform fee yet, and a parcel that owes one gets no rider."""
    market.service.clock.advance(timedelta(seconds=1))
    market.publish(rule("platform_fee", "0.00"), kind="platform")
    return market


@pytest.fixture
def give(market):
    def send(parcel, rider_id, by=None, version=None):
        version = version or done(market.operations.get(f"/parcels/{parcel}"))["version"]
        body = {"version": version, "rider_id": rider_id}
        return (by or market.operations).send("POST", f"/parcels/{parcel}/rider", body)

    return send


def booked(market, seller) -> str:
    parcel: str = done(seller.send("POST", "/parcels", market.to_point(seller, market.place())))[
        "id"
    ]
    return parcel


def rider_id(market) -> str:
    person = market.service.join(market.admin, "rider")
    found: str = person.session()["person"]["id"]
    return found


def test_only_operations_say_who_carries_a_parcel(free, give) -> None:
    seller, rider = free.seller(), rider_id(free)
    parcel, support = booked(free, seller), free.service.join(free.admin, "support")

    for person in (seller, support):
        assert refusal(give(parcel, rider, by=person, version=1))[0] == 403
    assert refusal(give(parcel, str(uuid4()))) == (404, "rider_not_found")
    not_a_rider = seller.session()["person"]["id"]
    assert refusal(give(parcel, not_a_rider)) == (404, "rider_not_found")
    assert refusal(give(parcel, rider, version=9)) == (409, "stale_version")
    given = done(give(parcel, rider))
    assert done(give(parcel, rider))["version"] == given["version"]


def test_a_leg_given_to_somebody_else_keeps_who_changed_it(free, give, query) -> None:
    parcel, first, second = booked(free, free.seller()), rider_id(free), rider_id(free)
    done(give(parcel, first))

    done(give(parcel, second))

    assert query(
        "SELECT rider_id::text, status, assigned_by::text FROM parcel_leg ORDER BY seq"
    ) == [
        (first, "SUPERSEDED", None),
        (second, "ASSIGNED", free.operations.session()["person"]["id"]),
    ]


def test_a_parcel_whose_fee_is_owed_gets_no_rider(market, give) -> None:
    parcel, rider = booked(market, market.seller()), rider_id(market)
    assert refusal(give(parcel, rider)) == (409, "not_possible_in_this_state")
