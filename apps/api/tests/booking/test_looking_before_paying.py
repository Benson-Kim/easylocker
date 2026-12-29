"""A buyer looks inside before they pay. What is not theirs goes back, and nobody pretends."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal

from app.features.parcels.consumers import recipient_consumers
from app.features.parcels.wiring import parcel_jobs
from app.partners import PARCEL_PARTNERS
from app.shared.consumers import Consumers, Lane
from worker.delivery import LaneWorker

APPLIED = ("APPLIED", None)


class Told:
    def __init__(self, trip):
        self.trip, self.sent = trip, []

    def refused(self, notice, *, message_id, timeout):
        self.sent.append(notice)

    sealed = put_back = refused

    def deliver(self):
        transactions = self.trip.market.service.kernel.transactions
        consumers = Consumers(recipient_consumers(PARCEL_PARTNERS, lambda: self))
        worker = LaneWorker(transactions, consumers, self.trip.clock, lane=Lane.MESSAGE)
        while worker.deliver_next():
            pass
        return self.sent


@pytest.fixture
def told(trip) -> Told:
    return Told(trip)


def refuse(phone, parcel, reason="NOT_ORDERED"):
    phone.device.record_unchecked("RECIPIENT_REFUSED", {"parcel_id": parcel, "reason": reason})
    return phone.sync()[-1]


def send_back(trip) -> int:
    return parcel_jobs(PARCEL_PARTNERS)[1].run(trip.market.service.kernel.transactions, trip.clock)


def seen(trip, parcel):
    return done(trip.seller.get(f"/parcels/{parcel}"))


def test_what_was_not_ordered_goes_back_by_itself(trip, told) -> None:
    parcel = trip.at_point(trip.book())

    assert refuse(trip.shop, parcel) == APPLIED

    shown = seen(trip, parcel)
    assert (shown["status"], shown["refusal_reason"]) == ("EXPIRED", "NOT_ORDERED")
    assert (shown["failed_attempts"], shown["uncounted_visits"]) == (0, 0)
    assert send_back(trip) == 0
    trip.clock.advance(timedelta(minutes=60))
    assert send_back(trip) == 1
    assert send_back(trip) == 0
    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNED"


def test_both_sides_hear_that_it_was_refused(trip, told) -> None:
    parcel = trip.at_point(trip.book())
    refuse(trip.shop, parcel)
    [notice] = told.deliver()
    assert (str(notice.parcel_id), notice.reason) == (parcel, "NOT_ORDERED")
    assert "not what they ordered" in notice.for_seller
    assert "If you did not refuse it" in notice.for_recipient


def test_a_shop_that_lies_about_a_refusal_does_not_stop_the_buyer(trip) -> None:
    parcel = trip.at_point(trip.book())
    refuse(trip.shop, parcel, "CHANGED_MIND")
    trip.road.work()

    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [APPLIED]

    trip.clock.advance(timedelta(minutes=60))
    assert send_back(trip) == 0
    assert trip.road.status(parcel) == "DELIVERED"


def test_a_refusal_at_a_door_without_a_word_on_how_waits_for_a_person_with_the_rider(trip) -> None:
    parcel = trip.at_hub(trip.book_to_door())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()

    assert refuse(trip.rider, parcel, "DAMAGED") == APPLIED

    shown = seen(trip, parcel)
    assert (shown["status"], shown["failed_attempts"]) == ("IN_TRANSIT", 0)
    trip.clock.advance(timedelta(minutes=60))
    assert send_back(trip) == 0


def test_a_refusal_on_the_road_to_a_shop_counts_for_nothing(trip, query) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    assert refuse(trip.rider, parcel) == APPLIED
    assert seen(trip, parcel)["refusal_reason"] is None
    counted = "SELECT count(*) FROM device_event_outcome WHERE 'REFUSAL_NOT_COUNTED' = ANY (flags)"
    assert query(counted) == [(1,)]


def test_a_refusal_after_the_delivery_counts_for_nothing(trip) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    assert refuse(trip.shop, parcel) == APPLIED
    assert trip.road.status(parcel) == "DELIVERED"


def test_nothing_goes_back_while_the_seller_has_not_said_if_the_money_came(trip) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))
    trip.paid_by_word(parcel, trip.shop)
    refuse(trip.shop, parcel)
    trip.clock.advance(timedelta(minutes=60))
    assert send_back(trip) == 0

    done(trip.answer(parcel, "confirm"))
    assert send_back(trip) == 1


def test_the_seller_need_not_wait_for_the_hour(trip) -> None:
    parcel = trip.at_point(trip.book())
    refuse(trip.shop, parcel)
    done(trip.ask_back(parcel))
    trip.clock.advance(timedelta(minutes=60))
    assert send_back(trip) == 0


def test_sealed_goods_are_announced_before_they_are_sent(trip, told) -> None:
    body = trip.market.to_point(trip.seller, trip.point) | {"sealed_goods": "COSMETICS"}
    parcel = done(trip.seller.send("POST", "/parcels", body))["id"]

    [notice] = told.deliver()
    assert "cosmetics" in notice.text
    assert seen(trip, parcel)["sealed_goods"] == "COSMETICS"


def test_nobody_hears_of_seals_on_any_other_parcel(trip, told) -> None:
    body = trip.market.to_point(trip.seller, trip.point)
    parcel = done(trip.seller.send("POST", "/parcels", body))["id"]
    assert told.deliver() == []
    assert seen(trip, parcel)["sealed_goods"] is None


def test_a_seller_cannot_seal_just_anything(trip) -> None:
    body = trip.market.to_point(trip.seller, trip.point) | {"sealed_goods": "PHONES"}
    assert refusal(trip.seller.send("POST", "/parcels", body)) == (422, "validation_failed")


def test_no_place_can_forbid_looking_inside(trip) -> None:
    host = trip.market.operations
    path = f"/locations/{trip.point}"
    version = done(host.get(path))["version"]
    capabilities = {"inspection_allowed": False, "checks_id": True}
    changed = done(host.send("PATCH", path, {"version": version, "capabilities": capabilities}))
    assert changed["capabilities"]["inspection_allowed"] is True
    assert changed["capabilities"]["checks_id"] is True
