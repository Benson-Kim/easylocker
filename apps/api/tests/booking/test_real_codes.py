"""A parcel from its booking to its recipient, or back to its seller, with the codes that people
really receive. Nothing on the way is a stand-in: phones pair, ask for codes, check them without
network and send signed events, and the application has the partners of a running system."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from devdb.identity import done, refusal
from devdb.places import rule
from devdb.road import another_code

from device_sim.clock import HOUR_MS

APPLIED = ("APPLIED", None)
BAD_GRANT = ("CONFLICT", "BAD_GRANT")


def test_from_the_booking_over_a_hub_and_a_point_to_the_recipient(trip, query) -> None:
    parcel = trip.book()
    assert trip.road.status(parcel) == "READY"
    assert not trip.rider.fetch()
    trip.collected(parcel)
    assert trip.road.status(parcel) == "IN_TRANSIT"
    trip.hub_desk.take(parcel, trip.rider.holder)
    assert trip.hub_desk.sync() == [APPLIED]
    assert trip.road.status(parcel) == "AT_HUB"
    trip.road.work()

    assert [grant.purpose for grant in trip.shop.fetch()] == ["HANDOVER"]
    assert trip.shop.labels == {parcel: trip.road.parcel(parcel)["tracking_number"]}
    assert not trip.hub_desk.fetch()
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    assert trip.road.status(parcel) == "AT_POINT"

    assert trip.shop.enter(parcel, trip.road.code(parcel, "handover")).outcome == "ACCEPTED"
    assert trip.shop.sync() == [APPLIED]

    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert shown["status"] == "DELIVERED"
    assert [step["movement"] for step in shown["handoffs"]] == [
        "COLLECT",
        "TRANSFER",
        "TRANSFER",
        "TRANSFER",
        "HANDOVER",
    ]
    assert query("SELECT purpose, status FROM access_grant ORDER BY created_at") == [
        ("collect", "consumed"),
        ("handover", "consumed"),
    ]
    assert query("SELECT action, outcome FROM access_log ORDER BY occurred_at") == [
        ("handover", "done")
    ]


def test_a_right_code_works_once_and_a_repeat_changes_nothing(trip, rows) -> None:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    assert trip.shop.enter(parcel, code).outcome == "ACCEPTED"
    assert trip.shop.enter(parcel, code).outcome == "ALREADY_USED"

    assert trip.shop.sync() == [APPLIED, APPLIED]
    before = rows("custody_event"), rows("audit_entry"), rows("outbox")

    assert {outcome for outcome, _ in trip.shop.sync_all_again()} == {"DUPLICATE"}

    assert (rows("custody_event"), rows("audit_entry"), rows("outbox")) == before
    assert trip.road.status(parcel) == "DELIVERED"


@pytest.mark.parametrize("wrong", ["code", "digits"])
def test_a_wrong_code_or_wrong_digits_open_nothing_and_count(trip, wrong, query) -> None:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    typed = (another_code(code), "5678") if wrong == "code" else (code, "5679")

    assert trip.shop.enter(parcel, *typed).outcome == "WRONG_CODE"
    trip.shop.sync()

    assert trip.road.status(parcel) == "AT_POINT"
    counted = "SELECT attempts, status FROM access_grant WHERE purpose = 'handover'"
    assert query(counted) == [(1, "armed")]
    assert {outcome for outcome, _ in trip.shop.sync_all_again()} == {"DUPLICATE"}
    assert query(counted) == [(1, "armed")]
    assert query("SELECT source_id::text, location_id::text FROM grant_rejection") == [
        (trip.shop.id, trip.point)
    ]
    assert trip.shop.enter(parcel, code).outcome == "ACCEPTED"
    assert trip.shop.sync() == [APPLIED]


def test_five_wrong_tries_lock_the_code_on_every_phone(trip, query) -> None:
    second = trip.road.second_desk(trip.point)
    parcel = trip.at_point(trip.book())
    second.fetch()
    code = trip.road.code(parcel, "handover")
    for _ in range(5):
        assert trip.shop.enter(parcel, another_code(code)).outcome == "WRONG_CODE"
    assert trip.shop.enter(parcel, code).outcome == "LOCKED"
    trip.shop.sync()

    assert query("SELECT status, attempts FROM access_grant WHERE purpose = 'handover'") == [
        ("locked", 5)
    ]
    assert second.enter(parcel, code).outcome == "ACCEPTED"
    trip.clock.advance(timedelta(minutes=1))
    second.fetch()
    assert not second.holds_code_for(parcel)
    trip.road.work()
    assert trip.road.inbox.codes(parcel, "handover") == [code]


def test_a_code_used_after_the_lock_goes_to_support(trip) -> None:
    second = trip.road.second_desk(trip.point)
    parcel = trip.at_point(trip.book())
    second.fetch()
    code = trip.road.code(parcel, "handover")
    for _ in range(5):
        trip.shop.enter(parcel, another_code(code))
    trip.shop.sync()
    trip.clock.advance(timedelta(minutes=1))

    second.enter(parcel, code)

    assert second.sync() == [BAD_GRANT]
    assert trip.road.status(parcel) == "AT_POINT"


def replace_code(trip, parcel) -> str:
    support = trip.support()
    [live] = [
        grant
        for grant in done(support.get(f"/parcels/{parcel}/access-grants"))["items"]
        if grant["purpose"] == "handover" and grant["status"] in ("issued", "pushed", "armed")
    ]
    body = {"version": live["version"], "reason": "seen_by_others"}
    done(support.send("POST", f"/access-grants/{live['id']}/replace", body))
    return trip.road.code(parcel, "handover")


def test_a_replaced_code_opens_nothing_once_the_phone_has_heard_of_it(trip) -> None:
    parcel = trip.at_point(trip.book())
    old = trip.road.code(parcel, "handover")
    new = replace_code(trip, parcel)
    trip.shop.fetch()

    assert trip.shop.enter(parcel, old).outcome == "WRONG_CODE"
    assert trip.shop.enter(parcel, new).outcome == "ACCEPTED"
    assert trip.shop.sync() == [APPLIED, APPLIED]


def test_an_old_code_that_an_offline_phone_accepted_ends_the_new_one(trip, query) -> None:
    parcel = trip.at_point(trip.book())
    old = trip.road.code(parcel, "handover")
    replace_code(trip, parcel)

    assert trip.shop.enter(parcel, old).outcome == "ACCEPTED"
    assert trip.shop.sync() == [APPLIED]

    assert trip.road.status(parcel) == "DELIVERED"
    assert query("SELECT flags FROM device_event_outcome WHERE 'KNOWN_RISK' = ANY (flags)")
    grants = "SELECT status FROM access_grant WHERE purpose = 'handover' ORDER BY generation"
    assert query(grants) == [("consumed",), ("revoked",)]


def test_an_expired_code_is_followed_by_one_the_phone_is_sent(trip) -> None:
    parcel = trip.at_point(trip.book())
    old = trip.road.code(parcel, "handover")
    [grant] = trip.shop.armed
    trip.clock.advance(timedelta(hours=73))

    assert trip.shop.enter(parcel, old).outcome == "EXPIRED"
    trip.shop.device.record_grant_use(grant)
    assert trip.shop.sync() == [APPLIED, BAD_GRANT]
    trip.road.run_job("access_grants.expire")
    new = trip.road.code(parcel, "handover")
    trip.shop.fetch()

    assert new != old
    assert trip.shop.enter(parcel, new).outcome == "ACCEPTED"
    assert trip.shop.sync() == [APPLIED]


def test_a_clock_that_was_set_back_does_not_keep_an_old_code_alive(trip) -> None:
    """The code reaches the server later than any honest phone could be offline with it."""
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    trip.clock.advance(timedelta(hours=80))
    trip.shop.device.clock.shift(-79 * HOUR_MS)

    trip.shop.device.record_grant_use(grant)

    assert trip.shop.sync() == [BAD_GRANT]
    assert done(trip.seller.get(f"/parcels/{parcel}"))["status"] == "AT_POINT"


def test_only_the_device_that_was_sent_a_code_can_prove_anything_with_it(trip) -> None:
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)

    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    trip.hub_desk.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)

    assert stranger.sync() == [BAD_GRANT]
    assert trip.hub_desk.sync() == [BAD_GRANT]
    assert trip.road.status(parcel) == "AT_POINT"


def test_a_place_that_no_longer_has_the_parcel_cannot_hand_it_over(trip) -> None:
    parcel = trip.at_point(trip.book())
    trip.rider.take(parcel, trip.shop.holder)
    trip.rider.sync()

    assert trip.shop.enter(parcel, trip.road.code(parcel, "handover")).outcome == "ACCEPTED"

    assert trip.shop.sync() == [("PENDING", "WAITING_FOR_HOLDER")]
    assert trip.road.status(parcel) == "IN_TRANSIT"


def test_two_offline_phones_hand_over_one_parcel_and_the_second_goes_to_support(trip) -> None:
    second = trip.road.second_desk(trip.point)
    parcel = trip.at_point(trip.book())
    second.fetch()
    code = trip.road.code(parcel, "handover")
    assert trip.shop.enter(parcel, code).outcome == "ACCEPTED"
    assert second.enter(parcel, code).outcome == "ACCEPTED"

    assert second.sync() == [APPLIED]
    assert trip.shop.sync() == [("CONFLICT", "GRANT_REUSED")]

    [found] = trip.road.exceptions(trip.support(), parcel)
    assert (found["kind"], found["device_id"]) == ("grant_reused", trip.shop.id)
    assert trip.road.status(parcel) == "DELIVERED"


def test_two_phones_that_sync_at_the_same_moment_deliver_once(trip, query) -> None:
    second = trip.road.second_desk(trip.point)
    for _ in range(3):
        parcel = trip.at_point(trip.book())
        second.fetch()
        code, together = trip.road.code(parcel, "handover"), Barrier(2)
        for phone in (trip.shop, second):
            phone.enter(parcel, code)

        def send(phone, together=together):
            together.wait()
            return phone.sync()

        with ThreadPoolExecutor(2) as pool:
            answers = sorted(pool.map(send, [trip.shop, second]))

        assert answers == [[APPLIED], [("CONFLICT", "GRANT_REUSED")]]
        assert query(
            f"SELECT count(*) FROM custody_event WHERE kind = 'HANDOVER' AND parcel_id = '{parcel}'"  # noqa: S608
        ) == [(1,)]


def test_a_day_without_network_that_syncs_late_twice_and_out_of_order(trip) -> None:
    """The shop takes the parcel and hands it over before the rider's phone, which is offline as
    well, has said that it took it from the hub. The recipient has the code from a release that
    still sent it before the parcel arrived."""
    parcel = trip.at_hub(trip.book())
    trip.road.work()
    assert trip.road.inbox.codes(parcel, "handover") == []
    code = trip.road.code_on_file(parcel, "handover")
    trip.shop.fetch()
    trip.shop.has_network = trip.rider.has_network = False
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.clock.advance(timedelta(hours=1))
    trip.shop.take(parcel, trip.rider.holder)
    trip.clock.advance(timedelta(hours=1))
    assert trip.shop.enter(parcel, another_code(code)).outcome == "WRONG_CODE"
    assert trip.shop.enter(parcel, code).outcome == "ACCEPTED"
    handed_over_at = trip.clock.now()
    assert trip.shop.sync() == trip.rider.sync() == []
    trip.clock.advance(timedelta(hours=9))
    trip.shop.has_network = trip.rider.has_network = True

    waits = ("PENDING", "WAITING_FOR_HOLDER")
    assert trip.shop.sync() == [waits, APPLIED, waits]
    assert trip.shop.sync_all_again()[-1] == ("DUPLICATE", None)
    assert trip.road.status(parcel) == "AT_HUB"
    assert trip.rider.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"

    for phone in (trip.rider, trip.shop):
        assert {outcome for outcome, _ in phone.sync_all_again()} == {"DUPLICATE"}
    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert shown["status"] == "DELIVERED"
    assert shown["delivered_at"].startswith(f"{handed_over_at:%Y-%m-%dT%H:%M}")
    assert trip.road.exceptions(trip.support(), parcel) == []


def test_the_phone_gets_the_code_only_after_the_seller_confirmed_the_payment(trip) -> None:
    done(trip.seller.send("PUT", "/pay-on-delivery/till", {"version": 0, "till": "55501"}))
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))
    code = trip.road.code(parcel, "handover")
    payment = f"/pay-on-delivery/{parcel}"
    assert not trip.shop.holds_code_for(parcel)

    trip.shop.device.record_unchecked("PAYMENT_CLAIMED", {"parcel_id": parcel})
    assert trip.shop.sync() == [APPLIED]
    assert not trip.shop.fetch()
    version = done(trip.seller.get(payment))["version"]
    done(trip.seller.send("POST", f"{payment}/confirm", {"version": version}))
    trip.shop.fetch()

    assert trip.shop.enter(parcel, code).outcome == "ACCEPTED"
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"


def test_a_rider_brings_it_to_the_door_with_a_code_fetched_before(trip) -> None:
    parcel = trip.at_hub(trip.book_to_door())
    last_hub = trip.road.desk(trip.last_hub)
    courier = trip.road.rider()
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    last_hub.take(parcel, trip.rider.holder)
    last_hub.sync()
    trip.road.work()
    assert not courier.fetch()
    trip.road.assign(parcel, courier)

    assert [grant.purpose for grant in courier.fetch()] == ["HANDOVER"]
    courier.has_network = False
    courier.take(parcel, last_hub.holder)
    assert courier.enter(parcel, trip.road.code(parcel, "handover")).outcome == "ACCEPTED"
    courier.has_network = True

    assert courier.sync() == [APPLIED, APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"
    assert not trip.rider.fetch()
    assert not last_hub.fetch()


def test_a_return_ends_with_the_sellers_own_code(trip) -> None:
    parcel = trip.at_hub(trip.book())
    trip.road.work()
    recipients_code = trip.road.code_on_file(parcel, "handover")
    trip.shop.fetch()
    trip.close(trip.point)
    asked = {"version": trip.road.parcel(parcel)["version"]}
    path = f"/parcels/{parcel}/return"
    trip.clock.advance(timedelta(seconds=1))
    trip.market.publish(rule("collect", "100.00"))
    assert refusal(trip.seller.send("POST", path, asked)) == (409, "return_not_priced")
    trip.clock.advance(timedelta(seconds=1))
    trip.market.publish(rule("return", "80.00"), rule("collect", "100.00"))

    done(trip.seller.send("POST", path, asked))
    trip.road.work()
    trip.shop.fetch()
    assert not trip.shop.holds_code_for(parcel)
    trip.road.assign(parcel, trip.rider)
    [back] = trip.rider.fetch()
    assert back.purpose == "RETURN"
    trip.rider.take(parcel, trip.hub_desk.holder, "RETURN", leg_id=back.leg_id)
    assert trip.rider.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNING"

    assert trip.rider.enter(parcel, recipients_code).outcome == "WRONG_CODE"
    assert trip.rider.enter(parcel, trip.road.code(parcel, "return")).outcome == "ACCEPTED"
    assert trip.rider.sync() == [APPLIED, APPLIED]
    assert trip.road.status(parcel) == "RETURNED"


def test_a_parcel_whose_fee_is_owed_gets_no_code(trip, query) -> None:
    trip.clock.advance(timedelta(seconds=1))
    trip.market.publish(rule("platform_fee", "10.00"), kind="platform")
    parcel = trip.book()

    assert trip.road.status(parcel) == "BOOKED"
    assert query("SELECT count(*) FROM access_grant") == [(0,)]


def test_no_code_leaves_a_trace_outside_the_message_to_its_holder(
    trip, capsys, caplog, query
) -> None:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    trip.shop.enter(parcel, another_code(code))
    trip.shop.enter(parcel, code)
    trip.shop.sync()
    trip.shop.fetch()

    codes = [code, *trip.road.inbox.codes(parcel, "collect")]
    written = capsys.readouterr()
    logged = written.out + written.err + caplog.text
    for table in ("audit_entry", "outbox", "parcel_event", "grant_batch_item", "device_event"):
        logged += str(query(f"SELECT t::text FROM {table} t"))  # noqa: S608
    quoted = [f"'{secret}'" for secret in codes] + [f'"{secret}"' for secret in codes]
    assert not [secret for secret in quoted if secret in logged]
