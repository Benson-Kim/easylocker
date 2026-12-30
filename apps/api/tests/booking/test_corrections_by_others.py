"""Nobody decides about their own parcel, an agreement is about what was so when it was written,
and a record that comes late is held against what two people wrote down."""

from datetime import timedelta
from uuid import UUID

import pytest
from devdb.identity import done, refusal

from app.features.custody.queries import objection_is_open
from app.features.identity.domain.notices import Notice
from device_sim.payloads import HolderRef

OWN = (403, "own_parcel")


def recipient(parcel):
    return HolderRef(kind="RECIPIENT", id=parcel)


@pytest.fixture
def two(trip):
    trip.sign_staff_in()
    return trip.support(), trip.support()


def ordered_by(trip, person):
    number = {"number": person.phone, "confirmation": person.phone}
    return trip.book(recipient={"name": "Me Myself", "phone": number})


def also_rides(trip, person):
    admin = trip.market.service.sign_in_again(trip.market.admin)
    body = {"full_name": "Asha", "phone": person.phone, "role": "rider"}
    done(admin.send("POST", admin.members, body))
    return HolderRef(kind="RIDER", id=person.session()["person"]["id"])


def open_tasks(trip, desk, parcel):
    path = f"/custody-exceptions?parcel_id={parcel}&status=open"
    return [(task["kind"], task["detail"]) for task in done(desk.person().get(path))["items"]]


def test_the_recipient_neither_writes_nor_agrees_nor_applies(trip, desk, two) -> None:
    me, other = two
    parcel = trip.at_point(ordered_by(trip, me))
    for _ in range(2):
        assert refusal(desk.write(me, parcel, recipient(parcel), recipient_agrees=True)) == OWN
    written = done(desk.write(other, parcel, recipient(parcel), recipient_agrees=True))
    ask = {"kind": "correct_holder", "subject_id": written["id"], "reason": "Spoke to the shop"}
    assert refusal(me.send("POST", "/approvals", ask)) == OWN
    asked = done(other.send("POST", "/approvals", ask))
    approve = f"/approvals/{asked['id']}/approve"
    assert refusal(me.send("POST", approve, {"version": asked["version"]})) == OWN
    third = trip.support()
    done(third.send("POST", approve, {"version": asked["version"]}))
    assert refusal(desk.apply(me, written, asked["id"])) == OWN
    done(desk.apply(third, written, asked["id"]))
    assert trip.road.status(parcel) == "DELIVERED"


def test_a_number_somebody_gave_us_to_call_is_theirs_too(trip, desk, two) -> None:
    me, other = two
    contact = {"contact": {"name": "Baba", "phone": "0722000111"}}
    done(me.send("PUT", "/account/emergency-contact", contact))
    number = {"number": "0722000111", "confirmation": "0722000111"}
    parcel = trip.at_point(trip.book(recipient={"name": "Baba", "phone": number}))
    assert refusal(desk.write(me, parcel, trip.rider.holder)) == OWN
    done(desk.write(other, parcel, trip.rider.holder))


def test_staff_do_nothing_else_with_their_own_parcel(trip, desk, two) -> None:
    me, _ = two
    parcel = trip.at_point(ordered_by(trip, me))
    trip.road.work()
    version = trip.road.parcel(parcel)["version"]
    assert refusal(trip.ask_back(parcel, me, staff_reason="PLACE_CLOSES")) == OWN
    here = {"version": version, "recipient_agreed": True}
    assert refusal(me.send("POST", f"/parcels/{parcel}/collect-here", here)) == OWN
    [code] = [
        item
        for item in done(me.get(f"/parcels/{parcel}/access-grants"))["items"]
        if item["purpose"] == "handover"
    ]
    again = {"reason": "not_received"}
    assert refusal(me.send("POST", f"/access-grants/{code['id']}/resend", again)) == OWN
    extra = {"kind": "extra_code", "subject_id": code["id"], "reason": "They lost it"}
    assert refusal(me.send("POST", "/approvals", extra)) == OWN


def test_nobody_names_themselves(trip, desk, two) -> None:
    first, _ = two
    me = also_rides(trip, first)
    parcel = trip.at_point(trip.book())
    assert refusal(desk.write(first, parcel, me)) == OWN

    waiting = trip.at_hub(trip.book_to_door())
    operations = trip.market.operations
    rider = also_rides(trip, operations)
    body = {"version": trip.road.parcel(waiting)["version"], "rider_id": rider.id}
    assert refusal(operations.send("POST", f"/parcels/{waiting}/rider", body)) == OWN


def test_an_agreement_ends_when_the_parcel_changed_hands_and_came_back(trip, desk, two) -> None:
    first, second = two
    parcel = trip.at_point(trip.book())
    written = done(desk.write(first, parcel, trip.hub_desk.holder))
    agreed = desk.approval(first, second, "correct_holder", written["id"])
    trip.clock.advance(timedelta(minutes=5))
    trip.shop.give(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.rider.take(parcel, trip.shop.holder)
    trip.rider.sync()
    trip.clock.advance(timedelta(minutes=5))
    trip.rider.give(parcel, trip.shop.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    for _ in range(2):
        assert refusal(desk.apply(first, written, agreed)) == (409, "holder_moved_on")
    done(desk.correct(parcel, trip.hub_desk.holder))


def test_a_correction_has_a_possible_time(trip, desk, two) -> None:
    first, _ = two
    booked = trip.clock.now()
    trip.clock.advance(timedelta(minutes=5))
    parcel = trip.at_point(trip.book())
    trip.clock.advance(timedelta(minutes=5))

    def at(moment, **more):
        return desk.write(first, parcel, trip.rider.holder, happened_at=moment.isoformat(), **more)

    before = (422, "before_the_booking")
    assert refusal(at(booked)) == before
    assert refusal(at(booked, corrects_last_handoff=True)) == before
    last = trip.clock.now() - timedelta(minutes=5, seconds=1)
    assert refusal(at(last))[1] in {"before_the_booking", "before_the_last_handoff"}
    done(at(trip.clock.now()))


def test_a_wrong_last_hand_off_is_put_right_with_its_own_time(trip, desk, two) -> None:
    first, _ = two
    parcel = trip.at_hub(trip.book())
    trip.clock.advance(timedelta(hours=1))
    really = trip.clock.now().isoformat()
    trip.clock.advance(timedelta(hours=1))
    trip.shop.take(parcel, trip.hub_desk.holder)
    assert trip.shop.sync() == [("APPLIED", None)]
    late = desk.write(first, parcel, trip.rider.holder, happened_at=really)
    assert refusal(late) == (422, "before_the_last_handoff")
    more = {"happened_at": really, "corrects_last_handoff": True}
    done(desk.write(first, parcel, trip.rider.holder, **more))


def test_a_late_record_that_says_the_same_needs_nobody(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    done(desk.correct(parcel, recipient(parcel), recipient_agrees=True))
    assert trip.shop.sync()[-1][0] == "DUPLICATE"
    assert trip.road.status(parcel) == "DELIVERED"
    assert open_tasks(trip, desk, parcel) == []


def test_a_late_record_that_says_otherwise_says_in_what(trip, desk) -> None:
    parcel, other = trip.at_point(trip.book()), trip.road.rider()
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    done(desk.correct(parcel, other.holder))
    trip.shop.sync()
    trip.clock.advance(timedelta(hours=72))
    trip.road.run_job("custody.recheck_pending")
    assert open_tasks(trip, desk, parcel) == [("not_holder", "CORRECTED_TO_ANOTHER")]


def test_a_rider_without_a_phone_can_have_it_and_cannot_be_sent(trip, desk, two) -> None:
    first, _ = two
    parcel = trip.at_hub(trip.book_to_door())
    trip.road.hold(trip.rider)
    trip.sign_staff_in()
    version = trip.road.parcel(parcel)["version"]
    body = {"version": version, "rider_id": trip.rider.holder.id}
    path = f"/parcels/{parcel}/rider"
    for _ in range(2):
        assert refusal(trip.market.operations.send("POST", path, body)) == (
            409,
            "rider_has_no_phone",
        )
    first = trip.support()
    assert done(desk.write(first, parcel, trip.rider.holder))["taker_has_no_device"] is True
    assert done(desk.write(first, parcel, trip.shop.holder))["taker_has_no_device"] is False


def told(trip):
    trip.road.work()
    service = trip.market.service
    service.deliver_codes()
    return {phone for phone, kind in service.phone.notices if kind is Notice.MADE_ANSWERABLE}


def objection(person, correction):
    return person.send("POST", f"/custody-corrections/{correction}/objection")


def test_a_rider_hears_that_they_answer_for_a_parcel_and_can_object(trip, desk, two) -> None:
    first, second = two
    parcel, victim = trip.at_point(trip.book()), trip.road.rider()
    written = done(desk.write(first, parcel, victim.holder))
    agreed = desk.approval(first, second, "correct_holder", written["id"])
    assert objection(victim.person, written["id"]).status_code == 404
    done(desk.apply(first, written, agreed))
    assert told(trip) == {victim.person.phone}

    [mine] = done(victim.person.get("/account/corrections"))["items"]
    assert (mine["parcel_id"], mine["objection"]) == (parcel, None)
    assert not {"evidence", "written_by", "applied_by"} & mine.keys()
    assert mine["parcel_ends_in"] == trip.road.parcel(parcel)["tracking_number"][-5:]
    assert done(trip.rider.person.get("/account/corrections"))["items"] == []
    assert objection(trip.rider.person, written["id"]).status_code == 404

    assert done(objection(victim.person, written["id"]))["objection"] == "open"
    for _ in range(2):
        assert refusal(objection(victim.person, written["id"])) == (409, "already_said")
    with trip.market.service.kernel.transactions.sessions() as session:
        assert objection_is_open(session, UUID(parcel))

    [task] = done(first.get(f"/custody-exceptions?parcel_id={parcel}&kind=unconfirmed"))["items"]
    assert task["detail"] == "HOLDER_OBJECTS"
    for person in (first, second, first):
        assert refusal(desk.resolve(person, task, "noted")) == (403, "third_person_needed")
    done(desk.resolve(trip.support(), task, "noted", answer="record_found"))
    [mine] = done(victim.person.get("/account/corrections"))["items"]
    assert mine["objection"] == "resolved"
    with trip.market.service.kernel.transactions.sessions() as session:
        assert not objection_is_open(session, UUID(parcel))


def test_whoever_objects_does_not_decide_it_and_nobody_with_a_part_takes_it(
    trip, desk, two
) -> None:
    first, second = two
    me = trip.support()
    rides = also_rides(trip, me)
    parcel = trip.at_point(trip.book())
    written = done(desk.write(first, parcel, rides))
    agreed = desk.approval(first, second, "correct_holder", written["id"])
    done(desk.apply(first, written, agreed))
    done(objection(me, written["id"]))
    path = f"/custody-exceptions?parcel_id={parcel}&kind=unconfirmed"
    [task] = done(first.get(path))["items"]
    third = (403, "third_person_needed")
    review = f"/custody-exceptions/{task['id']}/review"
    for person in (first, second, me):
        assert refusal(person.send("POST", review, {"version": task["version"]})) == third
        assert refusal(desk.resolve(person, task, "noted")) == third
    done(trip.support().send("POST", review, {"version": task["version"]}))


def test_a_seller_who_never_got_it_back_hears_it_and_can_object(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    trip.clock.advance(timedelta(days=30))
    trip.expire()
    trip.road.work()
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    trip.sign_staff_in()
    done(trip.ask_back(parcel))
    trip.road.work()
    trip.shop.give(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.rider.take(parcel, trip.shop.holder)
    trip.rider.sync()
    done(desk.correct(parcel, trip.seller_holder))
    assert trip.road.status(parcel) == "RETURNED"
    assert told(trip) == {trip.seller.phone}
    [mine] = done(trip.seller.get("/account/corrections"))["items"]
    assert (mine["parcel_id"], mine["to_kind"]) == (parcel, "SELLER")
    done(objection(trip.seller, mine["id"]))


def test_the_people_of_a_shop_hear_it_too(trip, desk, query) -> None:
    keeper = trip.market.seller("Duka la Kona")
    host = keeper.organisation_id
    shop = trip.market.place(host_organisation_id=host)
    query(
        f"WITH moved AS (UPDATE organisation SET kind = 'point_host'"  # noqa: S608
        f" WHERE id = '{host}' RETURNING id)"
        " UPDATE organisation_member SET organisation_kind = 'point_host',"
        " role_id = (SELECT id FROM role WHERE key = 'point_staff')"
        " WHERE organisation_id = (SELECT id FROM moved) RETURNING id"
    )
    parcel = trip.at_hub(trip.book())
    done(desk.correct(parcel, HolderRef(kind="LOCATION", id=shop)))
    assert told(trip) == {keeper.phone}
    [mine] = done(keeper.get("/account/corrections"))["items"]
    assert mine["parcel_id"] == parcel
    done(objection(keeper, mine["id"]))


def test_a_seller_reads_who_sent_it_back_and_can_deny_that_they_asked(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    denied = f"/parcels/{parcel}/return/not-asked"
    assert refusal(trip.seller.send("POST", denied)) == (409, "nobody_said_so")
    trip.clock.advance(timedelta(days=30))
    trip.expire()
    trip.road.work()
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    trip.sign_staff_in()
    first = trip.support()
    done(trip.ask_back(parcel, first, staff_reason="SELLER_ASKED"))
    text = trip.seller.get(f"/parcels/{parcel}").text
    seen = trip.seller.get(f"/parcels/{parcel}").json()
    assert (seen["return_asked_by"], seen["return_staff_reason"]) == ("OUR_STAFF", "SELLER_ASKED")
    assert first.session()["person"]["id"] not in text
    stranger = trip.market.seller("Other Shop")
    assert stranger.send("POST", denied).status_code == 404
    assert refusal(first.send("POST", denied)) == (409, "only_the_seller")
    done(trip.seller.send("POST", denied))
    assert refusal(trip.seller.send("POST", denied)) == (409, "already_said")
    [task] = done(first.get(f"/custody-exceptions?parcel_id={parcel}&kind=unconfirmed"))["items"]
    assert (task["detail"], task["person_id"]) == (
        "SELLER_DID_NOT_ASK",
        first.session()["person"]["id"],
    )
    assert refusal(desk.resolve(first, task, "noted")) == (403, "third_person_needed")
    done(desk.resolve(trip.support(), task, "noted", answer="your_shop_asked"))


def test_a_seller_who_asked_reads_that_they_did(trip) -> None:
    parcel = trip.at_point(trip.book())
    trip.clock.advance(timedelta(days=30))
    trip.expire()
    trip.road.work()
    trip.sign_staff_in()
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    done(trip.ask_back(parcel))
    seen = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (seen["return_asked_by"], seen["return_staff_reason"]) == ("SELLER", None)
    denied = trip.seller.send("POST", f"/parcels/{parcel}/return/not-asked")
    assert refusal(denied) == (409, "nobody_said_so")
