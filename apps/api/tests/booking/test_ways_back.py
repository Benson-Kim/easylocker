"""Nobody opens the door, the shop closes, the seller does not pick up. Every parcel still has a way
on or a way home, and nobody makes one up from a doorstep they never saw."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal
from devdb.places import rule

APPLIED = ("APPLIED", None)


def out_for_a_door(trip, **changes) -> str:
    parcel = trip.at_hub(trip.book_to_door(**changes))
    trip.rider.take(parcel, trip.hub_desk.holder)
    assert trip.rider.sync() == [APPLIED]
    return parcel


def in_vain(trip, parcel, reason="NOT_ANSWERING", rider=None):
    phone = rider or trip.rider
    phone.device.record_unchecked(
        "ATTEMPT_FAILED", {"parcel_id": parcel, "leg_id": None, "reason": reason}
    )
    return phone.sync()


def visits(trip, parcel) -> tuple[int, int]:
    found = trip.road.parcel(parcel)
    return found["failed_attempts"], found["uncounted_visits"]


def test_after_three_days_at_a_closed_door_the_seller_can_have_it_back(trip) -> None:
    parcel = out_for_a_door(trip)
    for day in range(3):
        assert refusal(trip.ask_back(parcel)) == (409, "return_not_possible")
        assert in_vain(trip, parcel) == [APPLIED]
        assert visits(trip, parcel) == (day + 1, 0)
        trip.clock.advance(timedelta(hours=4))
        trip.sign_staff_in()

    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (shown["status"], shown["can_request_return"]) == ("IN_TRANSIT", True)
    done(trip.ask_back(parcel))
    trip.road.work()
    trip.rider.fetch()
    trip.rider.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.rider.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNED"


def test_a_rider_cannot_use_up_the_tries_from_one_doorstep(trip) -> None:
    parcel = out_for_a_door(trip)
    for _ in range(4):
        assert in_vain(trip, parcel) == [APPLIED]

    assert visits(trip, parcel) == (1, 0)
    assert refusal(trip.ask_back(parcel)) == (409, "return_not_possible")


def test_a_visit_that_was_not_safe_costs_the_buyer_nothing_and_has_an_end(trip) -> None:
    parcel = out_for_a_door(trip)
    for _ in range(3):
        in_vain(trip, parcel, "UNSAFE")
        trip.clock.advance(timedelta(hours=4))
    trip.sign_staff_in()

    assert visits(trip, parcel) == (0, 3)
    assert refusal(trip.ask_back(parcel)) == (409, "return_not_possible")
    support = trip.support()
    assert refusal(trip.ask_back(parcel, support)) == (422, "reason_required")
    done(trip.ask_back(parcel, support, staff_reason="NOT_DELIVERABLE"))


def test_a_rider_who_did_not_wait_costs_the_buyer_nothing_unless_we_say_so(trip) -> None:
    parcel = out_for_a_door(trip)
    in_vain(trip, parcel, "LEFT_EARLY")
    assert visits(trip, parcel) == (0, 1)

    trip.clock.advance(timedelta(hours=4))
    trip.sign_staff_in()
    trip.market.set("delivery.left_early_counts", True)
    in_vain(trip, parcel, "LEFT_EARLY")
    assert visits(trip, parcel) == (1, 1)


def test_waiting_for_the_sellers_answer_is_no_failed_visit(trip) -> None:
    trip.take_pay_on_delivery()
    parcel = out_for_a_door(trip, pay_on_delivery="500")
    trip.paid_by_word(parcel, trip.rider)
    in_vain(trip, parcel, "PAYMENT_NOT_ANSWERED")

    assert visits(trip, parcel) == (0, 1)


def test_a_rider_who_blames_a_payment_nobody_spoke_of_is_not_believed(trip) -> None:
    parcel = out_for_a_door(trip)
    in_vain(trip, parcel, "PAYMENT_NOT_ANSWERED")

    assert visits(trip, parcel) == (1, 0)


def test_only_the_rider_who_has_the_parcel_was_at_the_door(trip, query) -> None:
    parcel, stranger = out_for_a_door(trip), trip.road.rider()

    assert in_vain(trip, parcel, rider=stranger) == [("PENDING", "WAITING_FOR_HOLDER")]

    trip.clock.advance(timedelta(hours=48))
    trip.sign_staff_in()
    trip.road.run_job("custody.recheck_pending")
    assert visits(trip, parcel) == (0, 0)
    counted = "SELECT count(*) FROM device_event_outcome WHERE 'VISIT_NOT_COUNTED' = ANY (flags)"
    assert query(counted) == [(1,)]


def test_a_visit_that_syncs_before_the_hub_has_said_a_word_still_counts(trip) -> None:
    parcel = trip.collected(trip.book_to_door())
    trip.hub_desk.take(parcel, trip.rider.holder)
    last = trip.road.rider()
    last.take(parcel, trip.hub_desk.holder)
    waiting = ("PENDING", "WAITING_FOR_HOLDER")
    assert in_vain(trip, parcel, rider=last) == [waiting, waiting]

    assert trip.hub_desk.sync() == [APPLIED]

    assert visits(trip, parcel) == (1, 0)


def test_a_visit_to_a_point_is_kept_and_counts_for_nothing(trip) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    assert in_vain(trip, parcel) == [APPLIED, APPLIED]
    assert visits(trip, parcel) == (0, 0)


@pytest.mark.parametrize("who", ["operations", "support"])
def test_our_staff_can_send_a_parcel_back_and_say_why(trip, query, who) -> None:
    parcel = trip.at_hub(trip.book())
    person = trip.market.operations if who == "operations" else trip.support()
    early = trip.ask_back(parcel, person, staff_reason="SELLER_NOT_REACHED")
    assert refusal(early) == (409, "return_not_possible")
    trip.close(trip.point)

    done(trip.ask_back(parcel, person, staff_reason="SELLER_NOT_REACHED"))

    [(kept,)] = query("SELECT snapshot FROM audit_entry WHERE action = 'parcel.return_requested'")
    assert kept["staff_reason"] == "SELLER_NOT_REACHED"
    trip.back_from_hub(parcel)


def test_our_staff_do_not_take_goods_from_a_buyer_whose_seller_is_still_asked(trip) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_hub(trip.book(pay_on_delivery="500"))
    trip.paid_by_word(parcel, trip.hub_desk)
    trip.close(trip.point)
    staff = trip.market.operations

    refused = trip.ask_back(parcel, staff, staff_reason="PLACE_CLOSES")
    assert refusal(refused) == (409, "answer_awaited")

    trip.clock.advance(timedelta(days=8))
    trip.chase()
    trip.sign_staff_in()
    done(trip.ask_back(parcel, trip.market.operations, staff_reason="SELLER_NOT_REACHED"))


def test_no_route_is_sold_that_a_parcel_cannot_come_home_from(trip) -> None:
    trip.clock.advance(timedelta(seconds=1))
    booking = trip.market.to_point(trip.seller, trip.point)
    trip.clock.advance(timedelta(seconds=1))
    trip.market.publish(rule("collect", "100.00"), rule("line_haul", "70.00"))

    quote = trip.market.quote(trip.seller, location_id=trip.point)
    assert quote["options"] == []
    assert "no_way_back" in {item["reason"] for item in quote["missing"]}
    assert refusal(trip.seller.send("POST", "/parcels", booking))[0] in (404, 409)


def test_a_parcel_going_back_is_not_announced_to_the_buyer_when_it_reaches_the_shop(
    trip, query
) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.close(trip.point)
    done(trip.ask_back(parcel))
    trip.road.work()

    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [APPLIED]

    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (shown["status"], shown["pickup_deadline"]) == ("RETURNING", None)
    assert query("SELECT count(*) FROM parcel_event WHERE type = 'ParcelAtPoint'") == [(0,)]
    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNED"
    closed = done(trip.market.operations.get(f"/locations/{trip.point}"))
    assert closed["status"] == "inactive"


def collect_here(trip, parcel, person, **more):
    body = {"version": trip.road.parcel(parcel)["version"], "recipient_agreed": True, **more}
    return person.send("POST", f"/parcels/{parcel}/collect-here", body)


def test_a_parcel_left_at_the_shop_next_door_is_collected_there(trip) -> None:
    parcel, support = out_for_a_door(trip), trip.support()
    assert refusal(collect_here(trip, parcel, support)) == (409, "not_at_a_point")
    in_vain(trip, parcel)
    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [APPLIED]
    trip.road.work()
    assert trip.road.status(parcel) == "AT_HUB"
    assert not trip.shop.fetch()
    for person in (trip.seller, trip.market.operations):
        assert collect_here(trip, parcel, person).status_code == 403
    assert collect_here(trip, parcel, support, recipient_agreed=False).status_code == 422

    done(collect_here(trip, parcel, support))

    trip.road.work()
    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert shown["status"] == "AT_POINT"
    assert shown["pickup_deadline"] is not None
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"


def test_nobody_collects_at_a_hub_or_at_a_shop_that_closes(trip) -> None:
    support = trip.support()
    at_hub = trip.at_hub(trip.book_to_door())
    assert refusal(collect_here(trip, at_hub, support)) == (409, "not_at_a_point")
    parcel = out_for_a_door(trip)
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.close(trip.point)
    assert refusal(collect_here(trip, parcel, support)) == (409, "location_unavailable")
