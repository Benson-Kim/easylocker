"""Which codes a phone is given, when, and how it is told to forget them."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from devdb.identity import done, refusal
from devdb.road import read_batch

APPLIED = ("APPLIED", None)


def waiting_for_a_courier(trip):
    """At the last hub before the recipient's door."""
    parcel, desk = trip.at_hub(trip.book_to_door()), trip.road.desk(trip.last_hub)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    desk.take(parcel, trip.rider.holder)
    desk.sync()
    trip.road.work()
    return parcel, desk


def test_a_rider_is_given_the_collect_code_once_the_parcel_is_theirs(trip) -> None:
    parcel, other = trip.book(), trip.road.rider()
    assert not trip.rider.fetch()
    trip.road.assign(parcel, trip.rider)

    [grant] = trip.rider.fetch()

    assert (grant.purpose, grant.from_holder.kind, grant.to_holder) == (
        "COLLECT",
        "SELLER",
        trip.rider.holder,
    )
    assert not other.fetch()
    assert not trip.shop.fetch()


def test_a_parcel_given_to_another_rider_leaves_the_first_phone_and_can_come_back(
    trip, query
) -> None:
    parcel, hub_two = waiting_for_a_courier(trip)
    first, second = trip.road.rider(), trip.road.rider()
    code = trip.road.code(parcel, "handover")
    for courier, idle in ((first, second), (second, first), (first, second)):
        trip.road.assign(parcel, courier)
        assert len(courier.fetch()) == 1
        assert not idle.fetch()

    first.take(parcel, hub_two.holder)
    assert first.enter(parcel, code).outcome == "ACCEPTED"
    assert first.sync() == [APPLIED, APPLIED]
    assert query("SELECT count(*) FROM access_grant WHERE purpose = 'handover'") == [(1,)]
    assert not first.fetch()


def test_two_phones_of_one_rider_that_report_one_collection_agree(trip) -> None:
    parcel, phones = trip.book(), trip.road.rider_with_two_phones()
    trip.road.assign(parcel, phones[0])
    for phone in phones:
        phone.fetch()
        phone.enter(parcel, trip.road.code(parcel, "collect"))

    assert [phone.sync() for phone in phones] == [[APPLIED], [("DUPLICATE", None)]]
    assert trip.road.exceptions(trip.support(), parcel) == []


def test_asking_again_changes_nothing_and_a_lost_answer_comes_again(trip, rows) -> None:
    trip.at_hub(trip.book())
    lost = done(trip.shop.ask())["batches"]
    counts = rows("grant_batch"), rows("audit_entry")

    assert done(trip.shop.ask())["batches"] == lost
    assert (rows("grant_batch"), rows("audit_entry")) == counts
    trip.shop.fetch()
    assert done(trip.shop.ask())["batches"] == []
    assert done(trip.shop.ask(held_through=0))["batches"] == lost
    assert rows("grant_batch") == counts[0]


def test_a_code_counts_as_armed_once_the_phone_says_that_it_has_it(trip, query) -> None:
    trip.at_hub(trip.book())
    status = "SELECT status FROM access_grant WHERE purpose = 'handover'"
    assert query(status) == [("issued",)]
    trip.shop.ask()
    assert query(status) == [("pushed",)]
    trip.shop.fetch()
    assert query(status) == [("armed",)]


def test_requests_at_once_make_one_message(trip, query) -> None:
    trip.shop.ask()
    for made in range(1, 4):
        trip.at_hub(trip.book())
        together = Barrier(4)

        def ask(_, together=together) -> list:
            together.wait()
            return done(trip.shop.ask())["batches"]

        with ThreadPoolExecutor(4) as pool:
            first, *others = pool.map(ask, range(4))

        assert others == [first] * 3
        messages = "SELECT count(*), max(sequence) FROM grant_batch WHERE device_id = '{}'"
        assert query(messages.format(trip.shop.id)) == [(made, made)]


def test_two_phones_of_one_place_that_ask_at_once_do_not_wait_for_each_other_forever(trip) -> None:
    second = trip.road.second_desk(trip.point)
    parcels = [trip.at_hub(trip.book()) for _ in range(4)]
    for _ in range(4):
        together = Barrier(2)

        def fetch(phone, together=together) -> int:
            together.wait()
            return len(phone.fetch())

        with ThreadPoolExecutor(2) as pool:
            assert set(pool.map(fetch, [trip.shop, second])) == {len(parcels)}
        parcels.append(trip.at_hub(trip.book()))


@pytest.mark.parametrize("purpose", ["sync", "pair"])
def test_a_request_signed_for_something_else_is_refused(trip, purpose) -> None:
    assert refusal(trip.shop.ask(sign_as=purpose)) == (401, "unauthenticated")


def test_a_phone_cannot_ask_for_the_codes_of_another(trip) -> None:
    trip.at_hub(trip.book())
    impostor = trip.hub_desk
    identity = impostor.device.identity
    impostor.device.identity = trip.shop.device.identity
    assert refusal(impostor.ask()) == (401, "unauthenticated")
    impostor.device.identity = identity
    assert done(impostor.ask())["batches"] == []


@pytest.mark.parametrize("body", [b"", b"[]", b'{"device_id": 1}'])
def test_an_unreadable_request_is_refused(trip, body) -> None:
    headers = {"Content-Type": "application/json", "Device-Signature": "0" * 128}
    sent = trip.market.service.client.post("/device-grants", content=body, headers=headers)
    assert refusal(sent) == (401, "unauthenticated")


def test_a_message_that_was_never_sent_cannot_be_confirmed(trip, query) -> None:
    trip.at_hub(trip.book())
    trip.shop.ask()
    assert refusal(trip.shop.ask(held_through=2)) == (409, "unknown_batch")
    assert query("SELECT status FROM access_grant WHERE purpose = 'handover'") == [("pushed",)]


def test_a_lost_phone_loses_every_code_and_the_people_get_new_ones(trip) -> None:
    second = trip.road.second_desk(trip.point)
    parcel = trip.at_point(trip.book())
    second.fetch()
    old = trip.road.code(parcel, "handover")
    trip.road.revoke(trip.shop)

    new = trip.road.code(parcel, "handover")
    assert new != old
    answer = done(trip.shop.ask())
    assert (answer["device_status"], answer["batches"]) == ("REVOKED", [])
    assert trip.shop.enter(parcel, old).outcome == "ACCEPTED"
    assert trip.shop.sync() == [("CONFLICT", "REVOKED_DEVICE")]
    assert trip.road.status(parcel) == "AT_POINT"
    second.fetch()
    assert second.enter(parcel, new).outcome == "ACCEPTED"
    assert second.sync() == [APPLIED]


def test_a_phone_that_was_told_to_forget_a_code_still_loses_it_when_it_is_stolen(trip) -> None:
    parcel, _ = waiting_for_a_courier(trip)
    first, second = trip.road.rider(), trip.road.rider()
    trip.road.assign(parcel, first)
    assert first.fetch()
    trip.road.assign(parcel, second)
    assert not first.fetch()
    old = trip.road.code(parcel, "handover")

    trip.road.revoke(first)

    assert trip.road.code(parcel, "handover") != old


def test_a_suspended_phone_is_given_nothing_and_keeps_what_it_has(trip) -> None:
    parcel = trip.at_point(trip.book())
    device = f"/devices/{trip.shop.id}"
    staff = trip.market.operations
    done(staff.send("POST", f"{device}/suspend", {"version": 1}))
    trip.road.work()

    answer = done(trip.shop.ask())

    assert (answer["device_status"], answer["batches"]) == ("SUSPENDED", [])
    assert trip.shop.holds_code_for(parcel)


def test_every_message_is_signed_for_the_phone_that_asked(trip) -> None:
    trip.at_hub(trip.book())
    [wire] = done(trip.shop.ask())["batches"]
    batch = read_batch(wire)
    assert batch.device_id == trip.shop.id
    assert batch.is_signed_by(trip.shop.device.platform_key)
    assert "code" not in str(wire)


def test_a_part_of_the_way_that_a_rider_is_on_is_not_given_away(trip) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()

    body = {
        "version": trip.road.parcel(parcel)["version"],
        "rider_id": trip.road.rider().holder.id,
    }
    given = trip.market.operations.send("POST", f"/parcels/{parcel}/rider", body)

    assert refusal(given) == (409, "no_leg_to_give")
