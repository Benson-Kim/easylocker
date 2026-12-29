"""A buyer does not want the parcel. It is the same whether a rider or a shop writes it down: no
try is lost, the parcel goes back, and the buyer is told. Nobody can use it to get rid of one."""

import re
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal

from app.features.parcels.wiring import parcel_jobs
from app.partners import PARCEL_PARTNERS
from device_sim.payloads import Position

APPLIED = ("APPLIED", None)
MINUTE = 60_000
GATE = Position(lat_e7=-12_676_000, lon_e7=368_108_000, accuracy_m=12)
AWAY = Position(lat_e7=-12_576_000, lon_e7=368_108_000, accuracy_m=12)
KIND = "refusal_in_doubt"


@pytest.fixture
def door(trip, database, post):
    return Door(trip, database, post)


class Door:
    def __init__(self, trip, database, post) -> None:
        self.trip, self.database, self.post, self.rider = trip, database, post, trip.rider

    def parcel(self, *, on_the_map=True, **changes) -> str:
        parcel = self.trip.at_hub(self.trip.book_to_door(**changes))
        self.rider.take(parcel, self.trip.hub_desk.holder)
        assert self.rider.sync() == [APPLIED]
        if on_the_map:
            with self.database.cluster.connect_admin(self.database.name) as connection:
                connection.execute(
                    "UPDATE address SET pin_latitude = -1.2676, pin_longitude = 36.8108"
                )
        return parcel

    def visit(self, *, met=True, rang=0, at=GATE, **changes):
        now = self.trip.road.now_ms()
        return {
            "id": str(uuid4()),
            "arrived_at_ms": now - MINUTE,
            "waited_ms": MINUTE,
            "has_number": True,
            "calls": [{"at_ms": now, "result": "CONNECTED"}] * rang,
            "left_because": None,
            "position_hash": self.rider.device.keep_beside(at) if at else None,
            "distance_to_place_m": None,
            "evidence_refs": [],
            "met": met,
            **changes,
        }

    def write(self, parcel, reason="NOT_ORDERED", **visit) -> None:
        fields = {"parcel_id": parcel, "reason": reason, "visit": self.visit(**visit)}
        self.rider.device.record_unchecked("RECIPIENT_REFUSED", fields)

    def refuse(self, parcel, reason="NOT_ORDERED", *, told=True, **visit) -> None:
        self.write(parcel, reason, **visit)
        assert self.rider.sync()[-1] == APPLIED
        if told:
            self.tell()

    def tell(self) -> None:
        self.post.work()
        self.post.arrive()

    def seen(self, parcel):
        return done(self.trip.seller.get(f"/parcels/{parcel}"))

    def pay(self, parcel):
        found = done(self.rider.person.get(f"/visits?parcel_id={parcel}"))["items"]
        return [(item["reason"], item["tries"], item["pay"]) for item in found]

    def send_back(self, minutes=60) -> int:
        self.trip.clock.advance(timedelta(minutes=minutes))
        self.trip.sign_staff_in()
        transactions = self.trip.market.service.kernel.transactions
        return parcel_jobs(PARCEL_PARTNERS)[1].run(transactions, self.trip.clock)

    def task(self, parcel):
        path = f"/custody-exceptions?parcel_id={parcel}&kind={KIND}"
        return done(self.trip.support().get(path))["items"]

    def decide(self, parcel, ruling, person=None):
        [task] = self.task(parcel)
        body = {"version": task["version"], "ruling": ruling, "resolution": "Called the buyer"}
        path = f"/custody-exceptions/{task['id']}/resolve"
        return (person or self.trip.support()).send("POST", path, body)

    def deny(self, parcel, person=None):
        path = f"/parcels/{parcel}/refusal-denied"
        return (person or self.trip.support()).send("POST", path, None)

    def buyer_read(self) -> list[str]:
        return [text for text in self.post.to("5678") if "refused parcel" in text]

    def seller_read(self) -> list[str]:
        return [text for text in self.post.to(self.trip.seller.phone[-9:]) if "buyer" in text]


def test_a_refusal_at_the_door_costs_no_try_is_paid_and_starts_the_way_back(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel, "DAMAGED")

    shown = door.seen(parcel)
    assert (shown["status"], shown["refusal_reason"]) == ("IN_TRANSIT", "DAMAGED")
    assert shown["refusal_in_doubt"] is False
    assert (shown["failed_attempts"], shown["uncounted_visits"]) == (0, 0)
    assert door.pay(parcel) == [("REFUSED", "NOT_COUNTED", "DUE")]
    assert door.task(parcel) == []
    assert door.send_back(59) == 0
    assert door.send_back(1) == 1


@pytest.mark.parametrize("earlier", ["whole visit", "reason alone"])
def test_the_older_form_is_the_same_refusal(door, earlier) -> None:
    parcel = door.parcel()
    visit = door.visit(rang=1)
    del visit["met"]
    fields = {"parcel_id": parcel, "leg_id": None, "reason": "REFUSED"}
    if earlier == "whole visit":
        fields["visit"] = visit
    door.rider.device.record_unchecked("ATTEMPT_FAILED", fields)
    assert door.rider.sync() == [APPLIED]
    door.tell()

    shown = door.seen(parcel)
    assert (shown["refusal_reason"], shown["failed_attempts"]) == ("NOT_SAID", 0)
    is_whole = earlier == "whole visit"
    assert door.pay(parcel) == [("REFUSED", "NOT_COUNTED", "DUE" if is_whole else "LOOK")]
    assert len(door.task(parcel)) == (0 if is_whole else 1)
    assert door.send_back() == is_whole


@pytest.mark.parametrize(
    ("visit", "pay"),
    [
        ({"at": AWAY}, "LOOK"),
        ({"met": False}, "LOOK"),
        ({"at": None}, "DUE"),
        ({"at": AWAY, "rang": 5}, "LOOK"),
    ],
    ids=["far away", "neither met nor called", "without a position", "called from far away"],
)
def test_a_rider_cannot_send_a_parcel_back_from_the_sofa(door, visit, pay) -> None:
    parcel = door.parcel()
    door.refuse(parcel, **visit)

    assert door.seen(parcel)["refusal_in_doubt"] is True
    assert [item["detail"] for item in door.task(parcel)] == ["NOT_SHOWN"]
    assert door.pay(parcel) == [("REFUSED", "NOT_COUNTED", pay)]
    assert door.send_back(24 * 60) == 0
    asked = door.trip.ask_back(parcel)
    assert refusal(asked) == (409, "return_not_possible")


def test_a_call_from_the_gate_is_enough(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel, met=False, rang=1)
    assert (door.task(parcel), door.send_back()) == ([], 1)


def test_where_no_map_shows_the_door_nobody_is_asked_to_have_been_near_it(door) -> None:
    parcel = door.parcel(on_the_map=False)
    door.refuse(parcel, at=None)
    assert (door.task(parcel), door.send_back()) == ([], 1)


def test_a_second_record_does_not_talk_the_doubt_away_and_tells_nobody_twice(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel, at=AWAY)
    door.trip.clock.advance(timedelta(minutes=30))
    door.refuse(parcel)

    assert len(door.task(parcel)) == 1
    assert door.send_back() == 0
    assert len(door.buyer_read()) == 1


def test_the_buyer_hears_of_it_and_how_to_object(door) -> None:
    door.refuse(door.parcel())
    [text] = door.buyer_read()
    assert re.search(
        r"You did not\? Call 0712000999 by \w+ \d+ \w+ \d\d:\d\d, or it goes back", text
    )
    [told] = door.seller_read()
    assert "It comes back to you, unless they object." in told


def test_nobody_is_told_that_it_goes_back_while_that_is_in_doubt(door) -> None:
    door.refuse(door.parcel(), at=AWAY)
    [text], [told] = door.buyer_read(), door.seller_read()
    assert "It stays until we know." in text
    assert "goes back" not in text
    assert "comes back" not in told
    assert "ask them first" in told


def test_a_message_to_the_wrong_number_told_the_buyer_nothing(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel)
    door.trip.clock.advance(timedelta(minutes=10))
    door.post.correct_phone(parcel, "0722000111")

    assert door.send_back(24 * 60) == 0
    assert [item["detail"] for item in door.task(parcel)] == ["NOT_TOLD"]


def test_a_buyer_who_gave_no_reason_and_their_seller_are_both_told(door) -> None:
    door.refuse(door.parcel(), "NOT_SAID")
    assert (len(door.buyer_read()), len(door.seller_read())) == (1, 1)
    assert "they gave no reason" in door.seller_read()[0]


def test_a_refusal_the_buyer_denies_waits_for_a_person_who_lets_it_go_out_again(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel)

    task = done(door.deny(parcel))
    assert (task["kind"], task["detail"]) == (KIND, "DENIED")
    assert door.send_back() == 0

    done(door.decide(parcel, "resumed"))
    shown = door.seen(parcel)
    assert (shown["status"], shown["refusal_reason"]) == ("IN_TRANSIT", None)
    assert door.send_back() == 0


def test_a_person_can_find_that_the_refusal_stands(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel, at=AWAY)
    assert door.send_back() == 0
    done(door.decide(parcel, "sent_back"))
    assert door.send_back(0) == 1


def test_a_task_that_was_open_already_says_that_the_buyer_denies_it(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel, at=AWAY)
    done(door.deny(parcel))
    assert [item["detail"] for item in door.task(parcel)] == ["DENIED"]


def test_denying_twice_is_one_task_and_only_staff_do_it(door) -> None:
    parcel = door.parcel()
    assert refusal(door.deny(parcel)) == (409, "not_refused")
    door.refuse(parcel)
    assert refusal(door.deny(parcel, door.trip.seller))[0] == 403
    assert refusal(door.deny(parcel, door.rider.person))[0] == 403
    assert done(door.deny(parcel))["id"] == done(door.deny(parcel))["id"]


def test_a_denial_that_comes_after_the_way_back_began_still_reaches_a_person(door) -> None:
    parcel = door.parcel()
    door.refuse(parcel)
    assert door.send_back() == 1
    done(door.deny(parcel))
    assert refusal(door.decide(parcel, "resumed")) == (409, "movement_refused")
    done(door.decide(parcel, "sent_back"))


def test_the_task_does_not_end_because_the_parcel_was_handed_on(door) -> None:
    trip, parcel = door.trip, door.parcel()
    door.refuse(parcel, at=AWAY)
    trip.clock.advance(timedelta(minutes=5))
    trip.hub_desk.take(parcel, door.rider.holder)
    trip.hub_desk.sync()
    trip.sign_staff_in()
    trip.road.run_job("custody.watch_parcels")
    assert [item["status"] for item in door.task(parcel)] == ["open"]


def test_a_phone_that_syncs_after_the_hub_took_it_back_still_says_that_it_was_refused(door) -> None:
    trip, parcel = door.trip, door.parcel()
    door.write(parcel)
    trip.hub_desk.take(parcel, door.rider.holder)
    trip.hub_desk.sync()
    assert door.rider.sync() == [APPLIED]
    door.tell()

    shown = door.seen(parcel)
    assert (shown["status"], shown["refusal_reason"]) == ("AT_HUB", "NOT_ORDERED")
    assert door.pay(parcel) == [("REFUSED", "NOT_COUNTED", "DUE")]
    assert door.send_back() == 1


def test_a_rider_who_left_it_at_the_shop_refuses_nothing_for_the_buyer(door) -> None:
    trip = door.trip
    parcel = trip.at_point(trip.book())
    door.write(parcel, at=None)
    door.rider.sync()
    assert door.seen(parcel)["status"] == "AT_POINT"


def test_a_denied_refusal_at_a_shop_gives_the_buyer_the_rest_of_their_time(door) -> None:
    trip = door.trip
    parcel = trip.at_point(trip.book())
    trip.shop.device.record_unchecked(
        "RECIPIENT_REFUSED", {"parcel_id": parcel, "reason": "CHANGED_MIND"}
    )
    assert trip.shop.sync()[-1] == APPLIED
    before = door.seen(parcel)
    assert before["status"] == "EXPIRED"

    done(door.deny(parcel))
    done(door.decide(parcel, "resumed"))

    after = door.seen(parcel)
    assert (after["status"], after["refusal_reason"]) == ("AT_POINT", None)
    assert after["pickup_deadline"] == before["pickup_deadline"]
