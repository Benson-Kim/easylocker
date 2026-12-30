"""People at the platform stop a parcel. The phone of whoever has it hears that it must stay."""

from dataclasses import replace

import pytest
from devdb.identity import done


class Stopped:
    def __init__(self):
        self.parcels = set()

    def among(self, parcel_ids):
        return [one for one in parcel_ids if str(one) in self.parcels]


@pytest.fixture
def stopped(trip):
    state, holds = trip.market.service.app.state, Stopped()
    state.supply_partners = replace(state.supply_partners, stopped=lambda session: holds)
    return holds


def must_stay(phone):
    return [item["parcel_id"] for item in done(phone.ask())["must_stay"]]


def test_whoever_has_it_hears_of_it_until_it_may_go(trip, stopped) -> None:
    first, second = trip.at_point(trip.book()), trip.at_point(trip.book())
    assert must_stay(trip.shop) == []

    stopped.parcels = {first}
    number = trip.road.parcel(first)["tracking_number"]
    assert done(trip.shop.ask())["must_stay"] == [{"parcel_id": first, "tracking_number": number}]
    assert must_stay(trip.shop) == [first]

    stopped.parcels = {first, second}
    assert must_stay(trip.shop) == sorted([first, second])
    stopped.parcels = set()
    assert must_stay(trip.shop) == []


def test_nobody_hears_of_a_parcel_that_they_do_not_have(trip, stopped) -> None:
    parcel = trip.at_hub(trip.book())
    stopped.parcels = {parcel}
    assert must_stay(trip.shop) == []
    assert must_stay(trip.rider) == []
    assert must_stay(trip.hub_desk) == [parcel]


def test_the_answer_never_says_why(trip, stopped) -> None:
    stopped.parcels = {trip.at_point(trip.book())}
    [item] = done(trip.shop.ask())["must_stay"]
    assert set(item) == {"parcel_id", "tracking_number"}


@pytest.mark.parametrize(("reason", "hears"), [("COMPLAINT", True), ("STOLEN", False)])
def test_a_phone_on_hold_still_hears_it_unless_it_was_taken(trip, stopped, reason, hears) -> None:
    parcel = trip.at_hub(trip.book())
    stopped.parcels = {parcel}
    done(trip.road.hold(trip.hub_desk, reason))

    answer = done(trip.hub_desk.ask())

    assert (answer["device_status"], answer["batches"]) == ("SUSPENDED", [])
    assert [item["parcel_id"] for item in answer["must_stay"]] == ([parcel] if hears else [])
