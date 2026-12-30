"""The record and the world differ: a phone is gone, a shop was offline while the seller cancelled,
a buyer put the wrong thing back. The truth can be written down, and never by one person alone."""

from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal

from device_sim.payloads import HolderRef

APPLIED = ("APPLIED", None)
REFUSED = ("CONFLICT", "BAD_GRANT")


def recipient(parcel) -> HolderRef:
    return HolderRef(kind="RECIPIENT", id=parcel)


def handed_over_without_a_code(trip) -> str:
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)
    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    assert stranger.sync() == [REFUSED]
    return parcel


def test_one_person_cannot_turn_a_refused_hand_over_into_a_delivery(trip, desk) -> None:
    parcel = handed_over_without_a_code(trip)
    first, second = desk.person(), trip.support()
    item = desk.found(parcel, "bad_grant")

    alone = desk.resolve(first, item, "accepted")

    assert refusal(alone) == (409, "approval_needed")
    body = {"kind": "accept_hand_over", "subject_id": item["id"], "reason": "He has it"}
    asked = done(first.send("POST", "/approvals", body))
    with_own_word = desk.resolve(first, item, "accepted", approval_id=asked["id"])
    assert refusal(with_own_word) == (409, "approval_needed")
    own = first.send("POST", f"/approvals/{asked['id']}/approve", {"version": 1})
    assert refusal(own) == (403, "second_person_needed")
    assert trip.road.status(parcel) == "AT_POINT"

    done(second.send("POST", f"/approvals/{asked['id']}/approve", {"version": 1}))
    done(desk.resolve(first, item, "accepted", approval_id=asked["id"]))

    assert trip.road.status(parcel) == "DELIVERED"


def test_an_approval_of_one_hand_over_does_not_fit_another(trip, desk) -> None:
    first, second = handed_over_without_a_code(trip), None
    one, other = desk.person(), trip.support()
    item = desk.found(first, "bad_grant")
    for subject, kind in ((str(uuid4()), "accept_hand_over"), (item["id"], "correct_holder")):
        given = desk.approval(one, other, kind, subject)
        refused = desk.resolve(one, item, "accepted", approval_id=given)
        assert refusal(refused) == (409, "approval_needed")
    assert second is None


def test_operations_cannot_be_the_second_person_for_a_hand_over(trip, desk) -> None:
    parcel = handed_over_without_a_code(trip)
    item = desk.found(parcel, "bad_grant")
    body = {"kind": "accept_hand_over", "subject_id": item["id"], "reason": "He has it"}
    assert trip.market.operations.send("POST", "/approvals", body).status_code == 403


def test_rejecting_needs_nobody_else(trip, desk) -> None:
    parcel = handed_over_without_a_code(trip)
    done(desk.resolve(desk.person(), desk.found(parcel, "bad_grant"), "rejected"))
    assert trip.road.status(parcel) == "AT_POINT"


def test_a_hand_over_whose_phone_is_gone_can_be_written_down_by_two(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.has_network = False
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.road.revoke(trip.shop)
    trip.road.work()

    without_asking = desk.write(desk.person(), parcel, recipient(parcel))
    assert refusal(without_asking) == (422, "recipient_must_agree")
    done(desk.correct(parcel, recipient(parcel), recipient_agrees=True))

    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (shown["status"], shown["delivered_at"] is not None) == ("DELIVERED", True)
    trip.road.work()
    trip.road.second_desk(trip.point).fetch()


def test_the_correction_is_a_new_entry_and_names_its_record(trip, desk, query) -> None:
    parcel = trip.at_point(trip.book())
    before = query("SELECT count(*) FROM custody_event")
    done(desk.correct(parcel, trip.rider.holder))

    [(kind, to_kind, named)] = query(
        "SELECT kind, to_kind, correction_id IS NOT NULL FROM custody_event"
        " ORDER BY chain_order DESC LIMIT 1"
    )
    assert (kind, to_kind, named) == ("CORRECTIVE", "RIDER", True)
    assert query("SELECT count(*) FROM custody_event") == [(before[0][0] + 1,)]
    kept = str(query("SELECT snapshot FROM audit_entry WHERE action LIKE 'custody.correct%'"))
    assert "book" not in kept


def test_a_correction_never_gets_round_a_payment(trip, desk) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))

    refused = desk.correct(parcel, recipient(parcel), recipient_agrees=True)

    assert refusal(refused) == (409, "movement_refused")
    assert trip.road.status(parcel) == "AT_POINT"
    done(trip.answer(parcel, "confirm"))
    done(desk.correct(parcel, recipient(parcel), recipient_agrees=True))


def test_what_was_approved_is_what_is_done(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    first, second = desk.person(), trip.support()
    written = done(desk.write(first, parcel, trip.rider.holder))
    elsewhere = done(desk.write(first, parcel, trip.hub_desk.holder))
    agreed = desk.approval(first, second, "correct_holder", written["id"])

    assert refusal(desk.apply(first, elsewhere, agreed)) == (409, "approval_needed")
    done(desk.apply(first, written, agreed))
    assert refusal(desk.apply(first, written, agreed)) == (409, "stale_version")
    late = desk.approval(first, second, "correct_holder", elsewhere["id"])
    assert refusal(desk.apply(first, elsewhere, late)) == (409, "holder_moved_on")


@pytest.mark.parametrize(
    ("holder", "refused"),
    [
        (HolderRef(kind="RIDER", id=str(uuid4())), (404, "holder_not_found")),
        (HolderRef(kind="LOCATION", id=str(uuid4())), (404, "holder_not_found")),
    ],
)
def test_nobody_invents_a_holder(trip, desk, holder, refused) -> None:
    parcel = trip.at_point(trip.book())
    person = desk.person()
    assert refusal(desk.write(person, parcel, holder)) == refused
    assert refusal(desk.write(person, parcel, trip.shop.holder)) == (409, "holder_is_right")
    ahead = (trip.clock.now() + timedelta(hours=1)).isoformat()
    future = desk.write(person, parcel, trip.rider.holder, happened_at=ahead)
    assert refusal(future) == (422, "time_in_the_future")
    for other in (trip.seller, trip.market.operations):
        assert desk.write(other, parcel, trip.rider.holder).status_code == 403


def test_a_correction_starts_from_whoever_can_have_given_it_away(trip, desk) -> None:
    booked, person = trip.book(), desk.person()
    never_left = desk.write(person, booked, recipient(booked), recipient_agrees=True)
    assert refusal(never_left) == (409, "holder_not_correctable")
    done(desk.correct(booked, trip.hub_desk.holder))
    assert trip.road.status(booked) == "IN_TRANSIT"

    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [APPLIED]
    undone = desk.write(desk.person(), parcel, trip.shop.holder)
    assert refusal(undone) == (409, "holder_not_correctable")


def put_back(trip) -> str:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    trip.shop.device.record_unchecked(
        "PUT_BACK",
        {
            "parcel_id": parcel,
            "leg_id": None,
            "from_holder": {"kind": "RECIPIENT", "id": parcel},
            "to_holder": trip.shop.holder.to_wire(),
            "handover_id": str(uuid4()),
            "grant_id": None,
            "position": None,
            "distance_to_place_m": None,
            "evidence_refs": [],
            "item_inside": True,
        },
    )
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DISPUTED"
    return parcel


def test_goods_put_back_are_a_task_with_a_day_and_can_go_home(trip, desk) -> None:
    parcel = put_back(trip)
    task = desk.found(parcel, "put_back")
    assert task["due_at"] == (trip.clock.now() + timedelta(hours=24)).isoformat().replace(
        "+00:00", "Z"
    )
    person = desk.person()
    assert refusal(desk.resolve(person, task, "noted")) == (422, "ruling_does_not_fit")

    done(desk.resolve(person, task, "sent_back"))

    assert trip.road.status(parcel) == "RETURNING"
    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNED"


def test_goods_put_back_by_mistake_can_be_handed_over_again_with_a_new_code(trip, desk) -> None:
    parcel = put_back(trip)
    done(desk.resolve(desk.person(), desk.found(parcel, "put_back"), "resumed"))

    assert trip.road.status(parcel) == "AT_POINT"
    trip.road.work()
    trip.shop.fetch()
    codes = trip.road.inbox.codes(parcel, "handover")
    assert len(codes) == 2
    trip.shop.enter(parcel, codes[-1])
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"


def taken_back_at_a_door(trip, report="WRONG_PARCEL", after=timedelta(minutes=10)):
    parcel, desk = trip.at_hub(trip.book_to_door()), trip.road.desk(trip.last_hub)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    desk.take(parcel, trip.rider.holder)
    desk.sync()
    trip.road.work()
    trip.road.assign(parcel, trip.rider)
    trip.rider.fetch()
    trip.rider.take(parcel, desk.holder)
    assert trip.rider.sync() == [APPLIED]
    trip.rider.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.rider.sync() == [APPLIED]
    trip.clock.advance(after)
    said = {"report": report} if report else {}
    trip.rider.device.record_unchecked(
        "PUT_BACK",
        {
            "parcel_id": parcel,
            "leg_id": None,
            "from_holder": {"kind": "RECIPIENT", "id": parcel},
            "to_holder": trip.rider.holder.to_wire(),
            "handover_id": str(uuid4()),
            "grant_id": None,
            "position": None,
            "distance_to_place_m": None,
            "evidence_refs": [],
            "item_inside": True,
            **said,
        },
    )
    return parcel, trip.rider.sync()


def test_a_rider_can_take_back_a_wrong_parcel_at_a_door_and_deliver_the_right_one(
    trip, desk
) -> None:
    parcel, answers = taken_back_at_a_door(trip)
    assert answers == [APPLIED]
    task = desk.found(parcel, "put_back")
    path = f"/custody-exceptions/{task['id']}"
    assert done(desk.person().get(path))["events"][0]["facts"]["report"] == "WRONG_PARCEL"

    done(desk.resolve(desk.person(), task, "resumed"))
    assert trip.road.status(parcel) == "IN_TRANSIT"
    trip.road.work()
    trip.rider.fetch()
    trip.rider.enter(parcel, trip.road.inbox.codes(parcel, "handover")[-1])
    assert trip.rider.sync() == [APPLIED]
    assert trip.road.status(parcel) == "DELIVERED"


def test_what_a_rider_took_back_can_go_home(trip, desk) -> None:
    parcel, _ = taken_back_at_a_door(trip, "DAMAGED")
    done(desk.resolve(desk.person(), desk.found(parcel, "put_back"), "sent_back"))
    trip.road.work()
    trip.rider.fetch()
    trip.rider.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.rider.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNED"


def test_a_rider_cannot_take_it_back_after_half_an_hour(trip) -> None:
    parcel, answers = taken_back_at_a_door(trip, after=timedelta(minutes=30))
    assert answers == [("CONFLICT", "AFTER_TERMINAL")]
    assert trip.road.status(parcel) == "DELIVERED"


def test_a_rider_who_takes_it_back_says_why(trip) -> None:
    silent, answers = taken_back_at_a_door(trip, report=None)
    assert answers[0][0] == "QUARANTINED"
    assert trip.road.status(silent) == "DELIVERED"


def test_a_box_taken_in_while_its_seller_cancelled_is_counted_and_comes_home_free(
    trip, desk
) -> None:
    parcel = trip.book()
    trip.shop.has_network = False
    trip.shop.take(parcel, trip.seller_holder, "COLLECT")
    body = {"version": trip.road.parcel(parcel)["version"], "reason": "CHANGED_MIND"}
    done(trip.seller.send("POST", f"/parcels/{parcel}/cancel", body))
    trip.shop.has_network = True

    assert trip.shop.sync() == [APPLIED]

    shown = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (shown["status"], shown["cancel_reason"]) == ("RETURNING", "CHANGED_MIND")
    trip.road.work()
    trip.close(trip.point)
    place = f"/locations/{trip.point}"
    assert done(trip.market.operations.get(place))["status"] == "draining"
    task = desk.found(parcel, "collected_after_cancel")
    assert task["due_at"] is not None
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.shop.sync() == [APPLIED]
    assert trip.road.status(parcel) == "RETURNED"
    assert done(trip.market.operations.get(place))["status"] == "inactive"


def test_a_rider_who_fetched_it_just_before_the_cancellation_brings_it_back(trip, query) -> None:
    parcel = trip.book()
    trip.road.assign(parcel, trip.rider)
    trip.rider.fetch()
    trip.rider.has_network = False
    trip.rider.enter(parcel, trip.road.code(parcel, "collect"))
    body = {"version": trip.road.parcel(parcel)["version"], "reason": "SOLD_ELSEWHERE"}
    done(trip.seller.send("POST", f"/parcels/{parcel}/cancel", body))
    trip.road.work()
    trip.rider.has_network = True

    assert trip.rider.sync() == [APPLIED]

    assert trip.road.status(parcel) == "RETURNING"
    assert query("SELECT price FROM parcel_leg WHERE kind = 'RETURN'") == [(0,)]
    trip.road.work()
    trip.rider.fetch()
    trip.rider.enter(parcel, trip.road.code(parcel, "return"))
    assert trip.rider.sync() == [APPLIED]


def test_a_rider_is_free_once_the_shop_has_handed_the_parcel_on(trip, desk, query) -> None:
    parcel = trip.at_hub(trip.book())
    trip.shop.fetch()
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.give(parcel, trip.shop.holder)
    assert trip.rider.sync() == [APPLIED, APPLIED]
    trip.clock.advance(timedelta(hours=25))
    trip.sign_staff_in()
    trip.road.run_job("custody.alert_unconfirmed")
    assert desk.found(parcel, "unconfirmed")
    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))

    assert trip.shop.sync() == [APPLIED]

    waiting = "SELECT count(*) FROM device_event_outcome WHERE awaiting_confirmation"
    assert query(waiting) == [(0,)]
    assert query("SELECT unconfirmed_handoffs FROM parcel") == [([],)]
    settled = desk.found(parcel, "unconfirmed", "resolved")
    assert (settled["ruling"], settled["resolved_by"]) == ("settled", None)


def test_the_next_riders_word_does_not_free_the_one_before(trip, query) -> None:
    """Only a device of whoever received it proves that they had it."""
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.give(parcel, trip.shop.holder)
    trip.rider.sync()
    other = trip.road.rider()
    other.take(parcel, trip.shop.holder)
    assert other.sync() == [APPLIED]

    waiting = "SELECT count(*) FROM device_event_outcome WHERE awaiting_confirmation"
    assert query(waiting) == [(1,)]


def test_honest_records_settle_by_themselves_however_late_the_missing_one_comes(trip, desk) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.has_network = False
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [("PENDING", "WAITING_FOR_HOLDER")]
    trip.clock.advance(timedelta(hours=72))
    trip.sign_staff_in()
    trip.road.run_job("custody.recheck_pending")
    assert desk.found(parcel, "not_holder")
    trip.rider.has_network = True

    assert trip.rider.sync() == [APPLIED]

    assert trip.road.status(parcel) == "AT_POINT"
    assert desk.found(parcel, "not_holder", "resolved")["ruling"] == "settled"


def test_what_a_person_has_decided_is_not_judged_again(trip, desk) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.has_network = False
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.clock.advance(timedelta(hours=49))
    trip.sign_staff_in()
    trip.road.run_job("custody.recheck_pending")
    done(desk.resolve(desk.person(), desk.found(parcel, "not_holder"), "rejected"))
    trip.rider.has_network = True

    assert trip.rider.sync() == [APPLIED]

    assert trip.road.status(parcel) == "IN_TRANSIT"
