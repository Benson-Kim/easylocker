"""A rider stood at a door that stayed shut. What they did is written down once, whenever it
arrives, and it says whether it used up a try of the buyer and whether the rider is paid."""

from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal

APPLIED = ("APPLIED", None)
WAITING = ("PENDING", "WAITING_FOR_HOLDER")
MINUTE = 60_000


@pytest.fixture
def door(trip):
    return Door(trip)


@pytest.fixture
def pin(database):
    def put(parcel=None, latitude=-1.2676, longitude=36.8108) -> None:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(
                "UPDATE address SET pin_latitude = %s, pin_longitude = %s WHERE %s::uuid IS NULL"
                " OR id = (SELECT destination_address_id FROM parcel WHERE id = %s::uuid)",
                (latitude, longitude, parcel, parcel),
            )

    return put


class Door:
    def __init__(self, trip) -> None:
        self.trip = trip

    def parcel(self, rider=None, **changes) -> str:
        trip = self.trip
        parcel = trip.at_hub(trip.book_to_door(**changes))
        phone = rider or trip.rider
        phone.take(parcel, trip.hub_desk.holder)
        assert phone.sync() == [APPLIED]
        return parcel

    def write(self, parcel, reason="NOT_ANSWERING", rider=None, *, waited=9, rang=3, **changes):
        """What the app keeps of one stop. It is not sent yet."""
        now = self.trip.road.now_ms()
        arrived = now - waited * MINUTE
        visit = {
            "id": str(uuid4()),
            "arrived_at_ms": arrived,
            "waited_ms": waited * MINUTE,
            "has_number": True,
            "calls": [{"at_ms": arrived + n * MINUTE, "result": "NO_ANSWER"} for n in range(rang)],
            "left_because": "RAIN" if reason == "LEFT_EARLY" else None,
            "position": None,
            "distance_to_place_m": None,
            "evidence_refs": [],
            **changes,
        }
        fields = {"parcel_id": parcel, "leg_id": None, "reason": reason, "visit": visit}
        (rider or self.trip.rider).device.record_unchecked("ATTEMPT_FAILED", fields)
        return visit

    def went(self, parcel, reason="NOT_ANSWERING", rider=None, **changes):
        visit = self.write(parcel, reason, rider, **changes)
        assert (rider or self.trip.rider).sync() == [APPLIED]
        return visit

    def seen(self, parcel, person=None):
        found = done((person or self.trip.rider.person).get(f"/visits?parcel_id={parcel}"))
        return list(reversed(found["items"]))

    def standing(self, parcel, person=None):
        return [(item["tries"], item["pay"]) for item in self.seen(parcel, person)]

    def tries(self, parcel):
        found = self.trip.road.parcel(parcel)
        return found["failed_attempts"], found["uncounted_visits"]

    def decide(self, person, item, pay, **more):
        body = {"version": item["version"], "pay": pay, "reason": "Asked the buyer", **more}
        return person.send("POST", f"/visits/{item['id']}/decide", body)


def test_a_rider_who_waited_and_called_is_paid_and_can_see_it(door) -> None:
    parcel = door.parcel()
    visit = door.went(parcel, distance_to_place_m=40)

    [shown] = door.seen(parcel)

    assert (shown["tries"], shown["pay"], shown["missing"]) == ("USED", "DUE", [])
    assert (shown["reason"], shown["visit_id"]) == ("NOT_ANSWERING", visit["id"])
    assert (shown["waited_ms"], shown["calls"], shown["distance_m"]) == (9 * MINUTE, 3, 40)
    assert shown["arrived_at"] < shown["ended_at"]
    assert door.tries(parcel) == (1, 0)


def test_what_is_missing_is_a_question_for_a_person_and_not_a_no(door) -> None:
    parcel = door.parcel()
    door.went(parcel, waited=2, rang=1, distance_to_place_m=2_000)

    [shown] = door.seen(parcel)

    assert (shown["pay"], shown["missing"]) == ("LOOK", ["WAIT", "CALLS", "FAR"])


def test_an_app_of_the_last_release_is_still_heard(door) -> None:
    parcel = door.parcel()
    old = {"parcel_id": parcel, "leg_id": None, "reason": "NOT_ANSWERING"}
    door.trip.rider.device.record_unchecked("ATTEMPT_FAILED", old)
    assert door.trip.rider.sync() == [APPLIED]

    [shown] = door.seen(parcel)

    assert (shown["pay"], shown["missing"]) == ("LOOK", ["NOT_SAID"])
    assert (shown["visit_id"], shown["waited_ms"], shown["calls"]) == (None, None, None)
    assert door.tries(parcel) == (1, 0)


def test_danger_is_paid_without_a_wait_or_a_call_and_costs_the_buyer_nothing(door) -> None:
    parcel = door.parcel()
    door.went(parcel, "UNSAFE", waited=0, rang=0, distance_to_place_m=900)

    assert door.standing(parcel) == [("KEPT", "DUE")]
    assert door.tries(parcel) == (0, 1)


def test_a_silent_seller_costs_the_buyer_nothing_and_the_rider_is_paid(door) -> None:
    door.trip.take_pay_on_delivery()
    parcel = door.parcel(pay_on_delivery="500")
    door.trip.paid_by_word(parcel, door.trip.rider)
    door.went(parcel, "PAYMENT_NOT_ANSWERED", waited=16, rang=0)

    assert door.standing(parcel) == [("KEPT", "DUE")]
    assert door.tries(parcel) == (0, 1)


def test_blaming_a_payment_nobody_spoke_of_is_looked_at(door) -> None:
    parcel = door.parcel()
    door.went(parcel, "PAYMENT_NOT_ANSWERED", waited=16)

    [shown] = door.seen(parcel)
    assert (shown["tries"], shown["pay"], shown["missing"]) == ("USED", "LOOK", ["NO_CLAIM"])


def test_leaving_early_is_written_down_and_is_not_paid(door) -> None:
    parcel = door.parcel()
    door.went(parcel, "LEFT_EARLY", waited=1, rang=0)

    [shown] = door.seen(parcel)
    assert (shown["tries"], shown["pay"]) == ("KEPT", "NOT_DUE")
    assert (shown["left_because"], shown["missing"]) == ("RAIN", ["LEFT_EARLY"])


def test_coming_back_after_the_rain_is_one_visit_and_is_paid(door) -> None:
    parcel = door.parcel()
    door.went(parcel, "LEFT_EARLY", waited=1, rang=0)
    door.trip.clock.advance(timedelta(hours=1))
    door.went(parcel)

    assert door.standing(parcel) == [("KEPT", "NOT_DUE"), ("SAME_VISIT", "DUE")]
    assert door.tries(parcel) == (0, 1)


def test_the_same_record_sent_again_changes_nothing(door) -> None:
    parcel = door.parcel()
    door.went(parcel)
    door.trip.rider.sync_all_again()

    assert door.standing(parcel) == [("USED", "DUE")]
    assert door.tries(parcel) == (1, 0)


def test_two_records_of_one_evening_are_paid_once(door) -> None:
    parcel = door.parcel()
    door.went(parcel)
    door.trip.clock.advance(timedelta(hours=3))
    door.went(parcel)
    door.trip.clock.advance(timedelta(hours=2))
    door.went(parcel)

    assert door.standing(parcel) == [
        ("USED", "DUE"),
        ("SAME_VISIT", "WITH_ANOTHER"),
        ("USED", "DUE"),
    ]


def test_a_visit_that_arrives_after_the_shop_took_the_parcel_still_counts(door) -> None:
    trip, parcel = door.trip, door.parcel()
    door.write(parcel)
    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [APPLIED]

    assert trip.rider.sync() == [APPLIED]

    assert door.standing(parcel) == [("USED", "DUE")]
    assert door.tries(parcel) == (1, 0)
    assert trip.road.status(parcel) == "AT_HUB"


def test_a_visit_made_after_the_parcel_was_handed_on_is_looked_at(door) -> None:
    trip, parcel = door.trip, door.parcel()
    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [APPLIED]
    trip.clock.advance(timedelta(hours=1))
    door.went(parcel, "UNSAFE")

    [shown] = door.seen(parcel)
    assert (shown["tries"], shown["pay"]) == ("NOT_COUNTED", "LOOK")
    assert shown["missing"] == ["HANDED_ON"]
    assert door.tries(parcel) == (0, 0)


def test_the_visits_of_two_days_count_in_whatever_order_they_arrive(door) -> None:
    trip, parcel = door.trip, door.parcel()
    colleague = trip.road.rider()
    door.write(parcel)
    trip.clock.advance(timedelta(hours=20))
    trip.sign_staff_in()
    trip.hub_desk.take(parcel, trip.rider.holder)
    assert trip.hub_desk.sync() == [APPLIED]
    colleague.take(parcel, trip.hub_desk.holder)
    assert colleague.sync() == [APPLIED]
    door.went(parcel, rider=colleague)

    assert trip.rider.sync() == [APPLIED]

    assert door.tries(parcel) == (2, 0)
    assert door.standing(parcel) == [("USED", "DUE")]
    assert door.standing(parcel, colleague.person) == [("USED", "DUE")]


def test_a_visit_that_arrives_after_the_delivery_is_paid_and_uses_up_nothing(door) -> None:
    trip, parcel = door.trip, door.parcel()
    colleague, desk = trip.road.rider(), trip.road.desk(trip.last_hub)
    door.write(parcel)
    desk.take(parcel, trip.rider.holder)
    assert desk.sync() == [APPLIED]
    trip.road.work()
    trip.road.assign(parcel, colleague)
    colleague.fetch()
    colleague.take(parcel, desk.holder)
    assert colleague.sync() == [APPLIED]
    colleague.enter(parcel, trip.road.code(parcel, "handover"))
    assert colleague.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"

    assert trip.rider.sync() == [APPLIED]

    assert door.standing(parcel) == [("NOT_COUNTED", "DUE")]
    assert door.tries(parcel) == (0, 0)


def test_a_visit_that_syncs_before_the_hub_has_said_a_word_is_kept_until_it_has(door) -> None:
    trip = door.trip
    parcel = trip.collected(trip.book_to_door())
    trip.hub_desk.take(parcel, trip.rider.holder)
    last = trip.road.rider()
    last.take(parcel, trip.hub_desk.holder)
    door.write(parcel, rider=last)
    assert last.sync() == [WAITING, WAITING]
    assert door.standing(parcel, last.person) == []

    assert trip.hub_desk.sync() == [APPLIED]

    assert door.standing(parcel, last.person) == [("USED", "DUE")]


def test_somebody_who_never_had_the_parcel_visited_nobody(door) -> None:
    trip, parcel = door.trip, door.parcel()
    stranger = trip.road.rider()
    door.write(parcel, rider=stranger)
    assert stranger.sync() == [WAITING]
    trip.clock.advance(timedelta(hours=48))
    trip.sign_staff_in()
    trip.road.run_job("custody.recheck_pending")

    assert door.standing(parcel, trip.support()) == []


def test_a_stop_with_several_parcels_is_paid_once_and_every_parcel_keeps_its_record(door) -> None:
    first, second, third = door.parcel(), door.parcel(), door.parcel()
    visit = door.went(first)
    door.went(second, id=visit["id"])
    door.went(third, id=visit["id"], waited=1, rang=0)

    [paid], [other], [last] = (door.seen(parcel) for parcel in (first, second, third))

    assert {item["visit_id"] for item in (paid, other, last)} == {visit["id"]}
    assert [item["pay"] for item in (paid, other, last)] == ["DUE", "WITH_STOP", "WITH_STOP"]
    assert [item["paid_with"] for item in (paid, other, last)] == [None, paid["id"], paid["id"]]
    assert [door.tries(parcel) for parcel in (first, second, third)] == [(1, 0)] * 3


def test_what_was_unclear_at_a_stop_needs_nobody_once_the_stop_is_paid(door) -> None:
    first, second = door.parcel(), door.parcel()
    visit = door.went(first, waited=1)
    door.went(second, id=visit["id"])

    [paid] = door.seen(second)
    assert paid["pay"] == "DUE"
    assert [(item["pay"], item["paid_with"]) for item in door.seen(first)] == [
        ("WITH_STOP", paid["id"])
    ]
    assert done(door.trip.support().get("/visits?pay=LOOK"))["items"] == []


def test_one_building_is_one_stop_whatever_the_phone_calls_it(door, pin) -> None:
    first, second = door.parcel(), door.parcel()
    pin()
    door.went(first)
    door.trip.clock.advance(timedelta(minutes=20))
    door.went(second)
    door.trip.clock.advance(timedelta(hours=2))
    third = door.parcel()
    pin()
    door.went(third)

    assert [door.standing(parcel)[0][1] for parcel in (first, second, third)] == [
        "DUE",
        "WITH_STOP",
        "DUE",
    ]


def test_two_places_are_two_stops_also_when_the_phone_kept_the_first_one_open(door, pin) -> None:
    first, second = door.parcel(), door.parcel()
    pin(first)
    pin(second, latitude=-1.2776)
    door.went(first, waited=9)
    door.trip.clock.advance(timedelta(minutes=5))
    door.went(second, waited=12)

    assert [door.standing(parcel)[0][1] for parcel in (first, second)] == ["DUE", "DUE"]


def test_two_stops_at_one_time_and_no_map_are_looked_at(door) -> None:
    first, second, later = door.parcel(), door.parcel(), door.parcel()
    door.went(first)
    door.trip.clock.advance(timedelta(minutes=5))
    door.went(second)
    door.trip.clock.advance(timedelta(minutes=30))
    door.went(later)

    [item] = door.seen(second)
    assert (item["pay"], item["missing"]) == ("LOOK", ["ONE_STOP"])
    assert done(door.decide(door.trip.support(), item, "DUE"))["pay"] == "DUE"
    assert door.standing(later) == [("USED", "DUE")]


def test_the_stop_of_another_rider_takes_nothing_away(door, pin) -> None:
    other = door.trip.road.rider()
    first, second = door.parcel(), door.parcel(other)
    pin()
    visit = door.went(first)
    door.went(second, rider=other, id=visit["id"])

    assert door.standing(second, other.person) == [("USED", "DUE")]


def test_when_the_paid_record_of_a_stop_falls_the_others_are_looked_at(door) -> None:
    first, second = door.parcel(), door.parcel()
    visit = door.went(first)
    door.went(second, id=visit["id"])
    support = door.trip.support()
    [paid] = door.seen(first, support)

    done(door.decide(support, paid, "NOT_DUE", was_there=False))

    [other] = door.seen(second, support)
    assert (other["pay"], other["paid_with"]) == ("LOOK", None)
    assert done(door.decide(support, other, "DUE"))["pay"] == "DUE"
    [paid] = door.seen(first, support)
    assert refusal(door.decide(support, paid, "DUE")) == (409, "already_given_back")


def test_a_decision_does_not_pay_a_stop_twice_either(door) -> None:
    first, second = door.parcel(), door.parcel()
    visit = door.went(first, waited=1)
    door.went(second, id=visit["id"], waited=1)
    support = door.trip.support()
    [one], [other] = door.seen(first, support), door.seen(second, support)

    assert done(door.decide(support, one, "DUE"))["pay"] == "DUE"

    [other] = door.seen(second, support)
    assert (other["pay"], other["paid_with"]) == ("WITH_STOP", one["id"])
    assert done(door.decide(support, other, "DUE"))["pay"] == "WITH_STOP"


def test_a_closed_shop_is_one_stop_for_all_its_parcels(door) -> None:
    trip, parcels = door.trip, []
    for _ in range(2):
        parcel = trip.at_hub(trip.book())
        trip.rider.take(parcel, trip.hub_desk.holder)
        trip.rider.sync()
        parcels.append(parcel)
    for parcel in parcels:
        door.went(parcel, "CLOSED", waited=1, rang=1)

    assert [door.standing(parcel)[0][1] for parcel in parcels] == ["DUE", "WITH_STOP"]


@pytest.mark.parametrize("arrived", [0, 2**53 - 1])
def test_a_phone_with_a_broken_clock_stops_nothing(door, arrived) -> None:
    parcel = door.parcel()
    door.went(parcel, arrived_at_ms=arrived, rang=0, has_number=False)
    door.trip.clock.advance(timedelta(minutes=1))
    door.went(parcel, "UNSAFE")

    [shown, _] = door.seen(parcel)
    assert (shown["pay"], shown["waited_ms"]) == ("DUE", 9 * MINUTE)


def test_the_distance_is_measured_here_when_the_place_is_known(door, database) -> None:
    parcel = door.parcel()
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE address SET pin_latitude = -1.2676, pin_longitude = 36.8108")
    there = {"lat_e7": -12_676_000, "lon_e7": 368_108_000, "accuracy_m": 12}
    away = {**there, "lat_e7": -12_576_000}
    door.went(parcel, position=there, distance_to_place_m=9_000)
    door.trip.clock.advance(timedelta(hours=5))
    door.went(parcel, position=away, distance_to_place_m=0)

    first, second = door.seen(parcel)
    assert (first["distance_m"], first["missing"]) == (0, [])
    assert 1_100 < second["distance_m"] < 1_120
    assert second["missing"] == ["FAR"]
    assert "lat" not in str(first)


def test_a_shop_that_was_shut_is_a_visit_too(door) -> None:
    trip = door.trip
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    door.went(parcel, "CLOSED", waited=1, rang=1)

    assert door.standing(parcel) == [("NOT_COUNTED", "DUE")]
    assert door.tries(parcel) == (0, 0)


def test_each_sees_what_is_theirs(door) -> None:
    trip, parcel = door.trip, door.parcel()
    door.went(parcel)
    other_seller, other_rider = trip.market.seller("Other shop"), trip.road.rider()

    assert door.seen(parcel, other_seller) == []
    assert door.seen(parcel, other_rider.person) == []
    [for_seller] = door.seen(parcel, trip.seller)
    assert (for_seller["tries"], for_seller["waited_ms"]) == ("USED", 9 * MINUTE)
    assert (for_seller["pay"], for_seller["rider_id"], for_seller["missing"]) == (None, None, None)
    [for_support] = door.seen(parcel, trip.support())
    assert for_support["rider_id"] == trip.rider.holder.id
    path = f"/visits/{for_support['id']}"
    assert refusal(other_seller.get(path)) == (404, "not_found")
    assert done(trip.seller.get(path))["pay"] is None


def test_support_finds_what_needs_a_person_and_settles_it(door, query) -> None:
    trip, parcel = door.trip, door.parcel()
    door.went(parcel, waited=2)
    support = trip.support()
    [item] = done(support.get("/visits?pay=LOOK"))["items"]
    assert refusal(door.decide(trip.rider.person, item, "DUE"))[0] == 403
    assert refusal(door.decide(trip.seller, item, "DUE"))[0] == 403

    decided = done(door.decide(support, item, "DUE"))

    assert (decided["pay"], decided["tries"]) == ("DUE", "USED")
    assert refusal(door.decide(support, item, "NOT_DUE")) == (409, "stale_version")
    assert done(support.get("/visits?pay=LOOK"))["items"] == []
    [(kept,)] = query("SELECT snapshot FROM audit_entry WHERE action = 'visit.decided'")
    assert kept["pay"] == "DUE"
    assert "Asked the buyer" not in str(kept)


def test_a_visit_nobody_made_gives_the_buyer_the_try_back(door) -> None:
    trip, parcel = door.trip, door.parcel()
    door.went(parcel, waited=0, rang=0)
    support = trip.support()
    [item] = door.seen(parcel, support)
    assert refusal(door.decide(support, item, "DUE", was_there=False))[0] == 422

    decided = done(door.decide(support, item, "NOT_DUE", was_there=False))

    assert (decided["pay"], decided["tries"]) == ("NOT_DUE", "GIVEN_BACK")
    assert door.tries(parcel) == (0, 0)
    again = door.decide(support, decided, "NOT_DUE", was_there=False)
    assert refusal(again) == (409, "already_given_back")
    assert door.tries(parcel) == (0, 0)


def test_one_evening_is_not_paid_twice_by_a_decision_either(door) -> None:
    trip, parcel = door.trip, door.parcel()
    door.went(parcel, waited=2)
    trip.clock.advance(timedelta(hours=1))
    door.went(parcel)
    support = trip.support()
    first, _ = door.seen(parcel, support)

    decided = done(door.decide(support, first, "DUE"))

    assert decided["pay"] == "WITH_ANOTHER"


@pytest.mark.parametrize(
    "changes",
    [
        {"left_because": "RAIN"},
        {"calls": [{"at_ms": 1, "result": "RANG_ONCE"}]},
        {"waited_ms": -1},
        {"id": "visit-1"},
        {"extra": 1},
    ],
)
def test_what_no_app_would_say_is_set_aside_and_the_log_goes_on(door, changes) -> None:
    trip, parcel = door.trip, door.parcel()
    door.write(parcel, **changes)
    assert trip.rider.sync() == [("QUARANTINED", "MALFORMED")]

    door.went(parcel)
    assert len(door.seen(parcel)) == 1


def test_the_server_says_what_it_can_read_and_how_long_to_wait(door) -> None:
    rider = door.trip.rider
    door.write(door.parcel())
    sent = rider.device.sign_batch(rider.device.batches()[0])
    headers = {"Content-Type": "application/json", "Device-Signature": sent.signature}
    client = door.trip.road.service.client
    answer = done(client.post("/device-events", content=sent.body, headers=headers))
    assert "ATTEMPT_FAILED.visit" in answer["accepts"]

    door.trip.market.set("visits.wait_minutes", 5)
    terms = done(rider.person.get("/visit-terms"))
    assert (terms["wait_ms"], terms["calls"], terms["near_m"]) == (5 * MINUTE, 3, 300)
    assert terms["seller_answer_ms"] == 15 * MINUTE
