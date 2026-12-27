"""A locked code, or a parcel that nothing happens to, becomes somebody's task with a last day. It
ends by itself when it is over, and comes back when it is not."""

from datetime import datetime, timedelta

import pytest
from devdb.identity import done, moment
from devdb.road import another_code

APPLIED = ("APPLIED", None)

STANDING_STILL = "SELECT count(*) FROM custody_exception WHERE kind = 'standing_still'"


def locked(trip) -> str:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    for _ in range(5):
        trip.shop.enter(parcel, another_code(code))
    trip.shop.sync()
    trip.road.work()
    return parcel


def replace_code(trip, person, parcel):
    listed = done(person.get(f"/parcels/{parcel}/access-grants"))["items"]
    [grant] = [item for item in listed if item["status"] == "locked"]
    body = {"version": grant["version"], "reason": "locked_out"}
    return person.send("POST", f"/access-grants/{grant['id']}/replace", body)


def ends(trip, parcel) -> datetime:
    return moment(trip.road.parcel(parcel)["pickup_deadline"])


def test_a_locked_code_reaches_the_buyer_and_support_within_the_hour(trip, desk) -> None:
    parcel = locked(trip)

    assert trip.road.inbox.locked == [parcel]
    task = desk.found(parcel, "code_locked")
    due = moment(task["due_at"])
    assert due == trip.clock.now() + timedelta(hours=1)
    trip.shop.sync()
    trip.road.work()
    assert desk.found(parcel, "code_locked")["id"] == task["id"]


def test_a_locked_code_costs_the_buyer_no_time_and_the_new_one_leaves_a_day(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    trip.clock.advance(ends(trip, parcel) - trip.clock.now() - timedelta(minutes=5))
    trip.sign_staff_in()
    trip.road.run_job("access_grants.expire")
    trip.road.work()
    trip.shop.fetch()
    code = trip.road.code(parcel, "handover")
    for _ in range(5):
        trip.shop.enter(parcel, another_code(code))
    trip.shop.sync()
    trip.road.work()
    trip.clock.advance(timedelta(minutes=10))

    assert trip.expire() == 0

    done(replace_code(trip, desk.person(), parcel))
    assert ends(trip, parcel) == trip.clock.now() + timedelta(hours=24)
    assert trip.expire() == 0


def test_whoever_types_wrong_codes_does_not_hold_a_shelf_for_ever(trip) -> None:
    parcel = locked(trip)
    trip.clock.advance(timedelta(hours=72 + 24 * 3))
    trip.sign_staff_in()

    assert trip.expire() == 1
    assert trip.road.status(parcel) == "EXPIRED"


def test_the_task_ends_when_the_parcel_is_handed_over(trip, desk) -> None:
    parcel = locked(trip)
    support = desk.person()
    done(replace_code(trip, support, parcel))
    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [APPLIED]

    assert trip.road.run_job("custody.watch_parcels") == 1

    settled = desk.found(parcel, "code_locked", "resolved")
    assert (settled["ruling"], settled["resolved_by"]) == ("settled", None)


def test_only_a_replacement_says_that_it_replaces_something(trip, desk) -> None:
    parcel = locked(trip)
    done(replace_code(trip, desk.person(), parcel))
    trip.road.work()

    sent = [item for item in trip.road.inbox.messages if item.purpose.value == "handover"]
    assert [item.is_another for item in sent] == [False, True]


def test_a_parcel_that_stands_still_becomes_a_task_once_and_again(trip, desk) -> None:
    parcel = trip.at_hub(trip.book())
    trip.clock.advance(timedelta(hours=23))
    assert trip.road.run_job("custody.watch_parcels") == 0
    trip.clock.advance(timedelta(hours=1))

    assert trip.road.run_job("custody.watch_parcels") == 1
    assert trip.road.run_job("custody.watch_parcels") == 0

    task = desk.found(parcel, "standing_still")
    assert (task["detail"], task["due_at"] is not None) == ("AT_HUB", True)
    done(desk.resolve(desk.person(), task, "noted", "The rider comes tomorrow"))
    assert trip.road.run_job("custody.watch_parcels") == 0
    trip.clock.advance(timedelta(hours=24))
    assert trip.road.run_job("custody.watch_parcels") == 1


def test_a_task_about_a_parcel_that_moved_on_ends_by_itself(trip, desk) -> None:
    parcel = trip.at_hub(trip.book())
    trip.clock.advance(timedelta(hours=24))
    trip.road.run_job("custody.watch_parcels")
    trip.clock.advance(timedelta(minutes=5))
    trip.sign_staff_in()
    trip.rider.take(parcel, trip.hub_desk.holder)
    assert trip.rider.sync() == [APPLIED]

    assert trip.road.run_job("custody.watch_parcels") == 1

    assert desk.found(parcel, "standing_still", "resolved")["ruling"] == "settled"


@pytest.mark.parametrize(("status", "hours"), [("RETURNING", 72), ("IN_TRANSIT", 10)])
def test_every_state_that_can_last_has_a_limit(trip, desk, query, status, hours) -> None:
    parcel = trip.at_hub(trip.book())
    if status == "RETURNING":
        trip.close(trip.point)
        done(trip.ask_back(parcel))
        trip.road.work()
        trip.road.assign(parcel, trip.rider)
        [back] = trip.rider.fetch()
        trip.rider.take(parcel, trip.hub_desk.holder, "RETURN", leg_id=back.leg_id)
    else:
        trip.rider.take(parcel, trip.hub_desk.holder)
    assert trip.rider.sync() == [APPLIED]
    trip.clock.advance(timedelta(hours=hours - 1))
    trip.road.run_job("custody.watch_parcels")
    assert query(STANDING_STILL) == [(0,)]
    trip.clock.advance(timedelta(hours=1))
    trip.road.run_job("custody.watch_parcels")
    assert query(STANDING_STILL) == [(1,)]

    assert desk.found(parcel, "standing_still")["detail"] == status


def test_a_broken_down_rider_is_replaced_by_two_people_of_support(trip, desk, query) -> None:
    parcel = trip.at_hub(trip.book_to_door())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    colleague = trip.road.rider()

    done(desk.correct(parcel, colleague.holder))

    assert trip.road.status(parcel) == "IN_TRANSIT"
    assert query("SELECT holder_kind, holder_id::text FROM parcel") == [
        ("RIDER", colleague.holder.id)
    ]
