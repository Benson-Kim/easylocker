"""How a parcel left us, as a claim or a court needs to know it."""

from datetime import timedelta
from uuid import uuid4

from devdb.identity import done, moment, refusal

from device_sim.payloads import HolderRef, TakenBy


def receipt(person, parcel):
    return person.get(f"/parcels/{parcel}/receipt")


def test_the_right_code_is_what_gave_it_out(trip) -> None:
    support = trip.support()
    parcel = trip.at_point(trip.book())
    assert refusal(receipt(support, parcel)) == (404, "not_given_out")
    code = trip.road.code(parcel, "handover")
    trip.shop.enter(parcel, code)
    given_at = trip.clock.now()
    trip.clock.advance(timedelta(hours=2))
    trip.shop.sync()
    seen = done(receipt(support, parcel))
    assert (seen["how"], seen["to_kind"], seen["from_kind"]) == ("code", "RECIPIENT", "LOCATION")
    assert (moment(seen["at"]), seen["clock_in_doubt"]) == (given_at, False)
    assert moment(seen["recorded_at"]) == trip.clock.now()
    assert seen["from_id"] == trip.point
    assert seen["given_by"]
    assert code not in receipt(support, parcel).text
    assert receipt(trip.seller, parcel).status_code == 403


def test_without_a_right_code_it_was_the_word_of_two(trip, desk, query) -> None:
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)
    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    stranger.sync()
    item, (first, second) = desk.found(parcel, "bad_grant"), (desk.person(), trip.support())
    assert refusal(receipt(first, parcel)) == (404, "not_given_out")
    agreed = desk.approval(first, second, "accept_hand_over", item["id"])
    done(desk.resolve(first, item, "accepted", approval_id=agreed))
    assert done(receipt(first, parcel))["how"] == "two_people"

    query("UPDATE custody_exception SET kind = 'not_holder' WHERE kind = 'bad_grant' RETURNING id")
    assert done(receipt(first, parcel))["how"] == "code"


def test_what_two_wrote_down_later_says_so(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    gone = HolderRef(kind="RECIPIENT", id=parcel)
    done(desk.correct(parcel, gone, recipient_agrees=True))
    seen = done(receipt(desk.person(), parcel))
    assert seen["how"] == "written_later"
    assert seen["correction_id"]


def test_a_code_that_was_replaced_is_no_right_one(trip) -> None:
    support = trip.support()
    parcel = trip.at_point(trip.book())
    old = trip.road.code(parcel, "handover")
    [grant] = [
        item
        for item in done(support.get(f"/parcels/{parcel}/access-grants"))["items"]
        if item["purpose"] == "handover"
    ]
    body = {"version": grant["version"], "reason": "seen_by_others"}
    done(support.send("POST", f"/access-grants/{grant['id']}/replace", body))
    trip.shop.enter(parcel, old)
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    assert done(receipt(support, parcel))["how"] == "old_code"


def test_goods_that_came_back_were_not_given_out(trip) -> None:
    support = trip.support()
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    done(receipt(support, parcel))
    said = {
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
    }
    trip.shop.device.record_unchecked("PUT_BACK", said)
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    assert refusal(receipt(support, parcel)) == (404, "not_given_out")


def test_who_came_is_said_only_where_somebody_was_asked(trip) -> None:
    support = trip.support()
    asked, silent = trip.at_point(trip.book()), trip.at_point(trip.book())
    came = TakenBy(who="RECIPIENT", id_seen=False)
    trip.shop.enter(asked, trip.road.code(asked, "handover"), taken_by=came)
    trip.shop.enter(silent, trip.road.code(silent, "handover"))
    trip.shop.sync()
    seen = done(receipt(support, asked))
    assert (seen["taken_by"], seen["id_seen"]) == ("RECIPIENT", False)
    seen = done(receipt(support, silent))
    assert (seen["taken_by"], seen["id_seen"]) == (None, None)
