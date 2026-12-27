"""Somebody whose work ended, a phone on hold, and a rider nobody hears of."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal

from app.features.identity.domain.notices import Notice

APPLIED = ("APPLIED", None)


def dismiss(trip, phone, boss=None):
    boss = boss or trip.market.admin
    user_id = phone.holder.id
    members = done(boss.get(f"{boss.members}?limit=100"))["items"]
    [member] = [item for item in members if item["user_id"] == user_id]
    body = {"version": member["version"], "reason": "Left the company"}
    done(boss.send("POST", f"{boss.members}/{member['id']}/remove", body))
    trip.road.work()


def standing(trip, phone):
    return done(trip.market.operations.get(f"/devices/{phone.id}"))


def tasks(trip, kind, status="open"):
    found = done(trip.support().get(f"/custody-exceptions?kind={kind}&status={status}"))
    return found["items"]


def with_a_parcel(trip):
    parcel = trip.collected(trip.book())
    trip.road.work()
    return parcel


def watch(trip):
    trip.road.run_job("custody.watch_parcels")


def pass_time(trip, **time):
    trip.clock.advance(timedelta(**time))
    trip.sign_staff_in()


def told(trip, notice=Notice.PHONE_ON_HOLD):
    trip.road.work()
    return [phone for phone, sent in trip.market.service.phone.notices if sent is notice]


def test_a_dismissed_riders_phone_stops_and_what_they_have_is_fetched(trip) -> None:
    parcel = with_a_parcel(trip)
    trip.rider.fetch()

    dismiss(trip, trip.rider)

    phone = standing(trip, trip.rider)
    assert (phone["status"], phone["suspension_reason"]) == ("suspended", "LEFT")
    assert phone["suspended_by"] is None
    assert told(trip) == [trip.rider.person.phone]
    [task] = tasks(trip, "left_with_parcels")
    assert (task["person_id"], task["device_id"]) == (trip.rider.holder.id, trip.rider.id)
    held = done(trip.support().get(f"/parcels?held_by_rider={task['person_id']}"))["items"]
    assert [item["id"] for item in held] == [parcel]


def test_the_task_ends_when_the_parcels_are_with_somebody_else(trip) -> None:
    parcel = with_a_parcel(trip)
    dismiss(trip, trip.rider)
    watch(trip)
    assert len(tasks(trip, "left_with_parcels")) == 1

    trip.hub_desk.take(parcel, trip.rider.holder)
    assert trip.hub_desk.sync() == [APPLIED]
    watch(trip)

    assert tasks(trip, "left_with_parcels") == []


def test_nobody_is_sent_for_when_they_have_nothing(trip) -> None:
    dismiss(trip, trip.rider)
    assert standing(trip, trip.rider)["status"] == "suspended"
    assert tasks(trip, "left_with_parcels") == []


def test_what_an_honest_rider_recorded_offline_before_is_kept_for_a_person(trip, desk) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.has_network = False
    trip.rider.take(parcel, trip.hub_desk.holder)
    dismiss(trip, trip.rider)
    trip.rider.has_network = True

    assert trip.rider.sync() == [("CONFLICT", "DEVICE_NOT_ACTIVE")]

    task = desk.found(parcel, "device_not_active")
    done(desk.resolve(desk.person(), task, "accepted"))
    assert trip.road.status(parcel) == "IN_TRANSIT"


def test_a_role_that_ends_elsewhere_does_not_touch_this_phone(trip) -> None:
    other = trip.market.seller("Duka la Pili")
    service = trip.market.service
    service.join(other, "rider", phone=trip.rider.person.phone)

    dismiss(trip, trip.rider, other)
    assert standing(trip, trip.rider)["status"] == "active"


def test_a_phone_of_somebody_with_another_working_role_goes_on(trip) -> None:
    phone = trip.rider.person.phone
    trip.market.service.set_password(phone)
    boss = trip.market.admin
    body = {"full_name": "New Person", "phone": phone, "role": "operations"}
    done(boss.send("POST", boss.members, body))
    members = done(boss.get(f"{boss.members}?limit=100"))["items"]
    [ride] = [
        item
        for item in members
        if item["user_id"] == trip.rider.holder.id and item["role"] == "rider"
    ]
    body = {"version": ride["version"], "reason": "Works at the desk now"}
    done(boss.send("POST", f"{boss.members}/{ride['id']}/remove", body))
    trip.road.work()
    assert standing(trip, trip.rider)["status"] == "active"


def test_a_phone_is_not_given_back_to_somebody_who_left(trip) -> None:
    dismiss(trip, trip.rider)
    assert refusal(trip.road.lift(trip.rider)) == (409, "work_ended")


def test_whoever_loses_their_phone_is_told_and_heard_within_a_day(trip) -> None:
    done(trip.road.hold(trip.rider))
    trip.road.work()

    assert told(trip) == [trip.rider.person.phone]
    [task] = tasks(trip, "phone_on_hold")
    due = (trip.clock.now() + timedelta(hours=24)).isoformat().replace("+00:00", "Z")
    assert (task["due_at"], task["detail"]) == (due, "SAFETY")

    done(trip.road.lift(trip.rider))
    trip.road.work()
    assert tasks(trip, "phone_on_hold") == []


def test_a_hold_needs_a_reason_and_a_note(trip) -> None:
    path = f"/devices/{trip.rider.id}/suspend"
    boss = trip.market.operations
    for body in ({}, {"reason": "SAFETY"}, {"reason": "LEFT", "note": "x"}, {"note": "x"}):
        sent = boss.send("POST", path, {"version": 1, **body})
        assert refusal(sent) == (422, "validation_failed")


@pytest.mark.parametrize("reason", ["STOLEN", "THEFT"])
def test_after_a_theft_somebody_else_lifts_the_hold(trip, reason) -> None:
    done(trip.road.hold(trip.rider, reason))
    assert refusal(trip.road.lift(trip.rider)) == (403, "second_person_needed")
    second = trip.market.service.join(trip.market.admin, "operations")
    done(trip.road.lift(trip.rider, second))


def test_a_stolen_shop_phone_loses_its_codes_and_the_buyer_gets_a_new_one(trip) -> None:
    parcel = trip.at_point(trip.book())
    before = trip.road.code(parcel, "handover")
    done(trip.road.hold(trip.shop, "STOLEN"))
    trip.road.work()
    assert trip.road.code(parcel, "handover") != before


def test_what_was_typed_is_in_no_trail_and_no_event(trip, query) -> None:
    done(trip.road.hold(trip.rider))
    found = query(
        "SELECT (SELECT count(*) FROM audit_entry WHERE snapshot::text LIKE '%helmet%')"
        " + (SELECT count(*) FROM outbox WHERE payload::text LIKE '%helmet%')"
    )
    assert found == [(0,)]


def test_a_rider_nobody_hears_of_is_called_and_then_it_is_escalated(trip) -> None:
    with_a_parcel(trip)
    pass_time(trip, hours=6, minutes=44)
    watch(trip)
    assert tasks(trip, "rider_silent") == []

    pass_time(trip, minutes=2)
    watch(trip)
    watch(trip)
    [task] = tasks(trip, "rider_silent")
    assert task["person_id"] == trip.rider.holder.id

    pass_time(trip, minutes=15)
    watch(trip)
    assert len(tasks(trip, "rider_silent", "escalated")) == 1


def test_a_task_somebody_took_up_is_not_escalated(trip) -> None:
    with_a_parcel(trip)
    pass_time(trip, hours=7)
    watch(trip)
    [task] = tasks(trip, "rider_silent")
    support = trip.support()
    path = f"/custody-exceptions/{task['id']}/review"
    done(support.send("POST", path, {"version": task["version"]}))
    pass_time(trip, hours=1)
    watch(trip)
    assert tasks(trip, "rider_silent", "escalated") == []


def test_a_rider_whose_phone_speaks_is_not_missed(trip) -> None:
    with_a_parcel(trip)
    pass_time(trip, hours=6, minutes=30)
    trip.rider.device.record_unchecked(
        "HEARTBEAT",
        {
            "battery_pct": 50,
            "mains": False,
            "unsynced": 0,
            "booted": False,
            "open_compartment_ids": [],
        },
    )
    trip.rider.sync()
    pass_time(trip, minutes=30)
    watch(trip)
    assert tasks(trip, "rider_silent") == []


def test_the_call_ends_when_the_rider_is_heard_of_and_is_not_raised_for_the_same_silence(
    trip,
) -> None:
    parcel = with_a_parcel(trip)
    pass_time(trip, hours=7)
    watch(trip)
    [task] = tasks(trip, "rider_silent")
    support = trip.support()
    body = {"version": task["version"], "ruling": "noted", "resolution": "Flat tyre, all well."}
    done(support.send("POST", f"/custody-exceptions/{task['id']}/resolve", body))
    watch(trip)
    assert tasks(trip, "rider_silent") == []

    trip.hub_desk.take(parcel, trip.rider.holder)
    trip.hub_desk.sync()
    watch(trip)
    assert tasks(trip, "rider_silent") == []


def test_support_sees_whom_to_call_in_order_and_only_then(trip, query) -> None:
    rider = trip.rider.person
    named = {"contact": {"name": "Achieng", "phone": "0733111222"}}
    done(rider.send("PUT", "/account/emergency-contact", named))
    assert done(rider.get("/account/emergency-contact"))["phone"] == "+254733111222"
    with_a_parcel(trip)
    pass_time(trip, hours=7)
    watch(trip)
    [task] = tasks(trip, "rider_silent")
    path = f"/custody-exceptions/{task['id']}/calls"

    calls = done(trip.support().get(path))["calls"]

    assert [call["who"] for call in calls] == ["RIDER", "NAMED_PERSON", "CARRIER", "EMERGENCY"]
    assert calls[1] == {"who": "NAMED_PERSON", "name": "Achieng", "phone": "+254733111222"}
    assert calls[3]["phone"] == "999"
    shown = "SELECT count(*) FROM audit_entry WHERE action = 'custody_exception.numbers_shown'"
    assert query(shown) == [(1,)]
    assert query("SELECT count(*) FROM audit_entry WHERE snapshot::text LIKE '%733111222%'") == [
        (0,)
    ]
    assert refusal(trip.market.operations.get(path)) == (403, "missing_permission")

    done(rider.send("PUT", "/account/emergency-contact", {"contact": None}))
    assert done(trip.support().get(path))["calls"][1]["phone"] is None


def test_a_parcel_with_a_rider_is_a_task_four_hours_after_it_was_expected(trip, desk) -> None:
    parcel = with_a_parcel(trip)
    pass_time(trip, hours=9, minutes=59)
    watch(trip)
    assert [item for item in tasks(trip, "standing_still") if item["parcel_id"] == parcel] == []
    pass_time(trip, minutes=2)
    watch(trip)
    assert desk.found(parcel, "standing_still")["detail"] == "IN_TRANSIT"
