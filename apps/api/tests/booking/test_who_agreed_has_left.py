"""What two people agreed to counts only while both still work here and may still decide."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal
from devdb.places import EVERY_DAY, new_location, terms_of


def leaves(market, person) -> None:
    held = _membership(market, person)
    path = f"{market.admin.members}/{held['id']}/remove"
    done(market.admin.send("POST", path, {"version": held["version"]}))


def only_rides_now(market, person) -> None:
    held = _membership(market, person)
    path = f"{market.admin.members}/{held['id']}/role"
    done(market.admin.send("PUT", path, {"version": held["version"], "role": "rider"}))


def _membership(market, person):
    listed = done(market.admin.get(f"{market.admin.members}?limit=100"))["items"]
    return next(item for item in listed if item["phone"] == person.phone)


def extra_code(trip, desk, first, second):
    """A code past the limit, for goods of value."""
    parcel = trip.at_point(trip.book())
    for _ in range(5):
        trip.shop.enter(parcel, "000000")
    trip.shop.sync()
    trip.road.work()
    grants = done(first.get(f"/parcels/{parcel}/access-grants"))["items"]
    grant = next(item for item in grants if item["purpose"] == "handover")
    body = {"version": grant["version"], "reason": "locked_out", "person_checked": True}
    path = f"/access-grants/{grant['id']}/replace"
    assert refusal(first.send("POST", path, body)) == (409, "second_person_needed")
    agreed = desk.approval(first, second, "extra_code", grant["id"])
    return lambda person: person.send("POST", path, {**body, "approval_id": agreed})


def accept_hand_over(trip, desk, first, second):
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)
    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    stranger.sync()
    item = desk.found(parcel, "bad_grant")
    agreed = desk.approval(first, second, "accept_hand_over", item["id"])
    return lambda person: desk.resolve(person, item, "accepted", approval_id=agreed)


def correct_holder(trip, desk, first, second):
    parcel = trip.at_point(trip.book())
    written = done(desk.write(first, parcel, trip.rider.holder))
    agreed = desk.approval(first, second, "correct_holder", written["id"])
    return lambda person: desk.apply(person, written, agreed)


@pytest.mark.parametrize("kind", [extra_code, accept_hand_over, correct_holder])
@pytest.mark.parametrize("goes", [leaves, only_rides_now])
@pytest.mark.parametrize("who", ["asker", "approver"])
def test_no_step_is_taken_once_one_of_the_two_is_gone(trip, desk, kind, goes, who) -> None:
    trip.market.set("grants.max_codes", 1)
    trip.market.set("grants.second_person_above_value", "1.00")
    first, second = trip.support(), trip.support()
    step = kind(trip, desk, first, second)
    gone, stays = (first, second) if who == "asker" else (second, first)
    trip.sign_staff_in()
    goes(trip.market, gone)

    refused = step(stays)

    assert refusal(refused) == (409, "approval_needed")
    assert "Ask again" in refused.json()["error"]["message"]


@pytest.mark.parametrize("kind", [extra_code, accept_hand_over, correct_holder])
def test_the_step_is_taken_while_both_are_here(trip, desk, kind) -> None:
    trip.market.set("grants.max_codes", 1)
    trip.market.set("grants.second_person_above_value", "1.00")
    first, second = trip.support(), trip.support()
    done(kind(trip, desk, first, second)(second))


def test_new_terms_are_not_approved_for_somebody_who_left(market) -> None:
    asker, path = (
        market.service.join(market.admin, "operations"),
        f"/locations/{market.place()}/terms",
    )
    version = done(asker.get(path))["version"]
    today = market.service.clock.now().date().isoformat()
    better = terms_of(version, commission="25.00") | {"effective_from": today}
    done(asker.send("PUT", path, better))
    leaves(market, asker)

    now = {"version": version + 1}
    refused = market.operations.send("POST", f"{path}/approve", now)

    assert refusal(refused) == (409, "asker_left")
    done(market.operations.send("POST", f"{path}/withdraw", now))


def test_a_place_does_not_open_for_somebody_who_left(market) -> None:
    asker = market.service.join(market.admin, "operations")
    place = done(asker.send("POST", "/locations", new_location()))["id"]
    path = f"/locations/{place}"
    hours = {"version": 1, "weekly": EVERY_DAY, "exceptions": []}
    done(asker.send("PUT", f"{path}/opening-hours", hours))
    done(asker.send("PUT", f"{path}/terms", terms_of()))
    asked = done(asker.send("POST", f"{path}/activation-requests", {"version": 2, "reason": "Now"}))
    leaves(market, asker)

    decision = f"/activation-requests/{asked['id']}"
    refused = market.operations.send("POST", f"{decision}/approve", {"version": 1})

    assert refusal(refused) == (409, "asker_left")
    assert done(market.operations.get(path))["status"] == "planned"
    done(market.operations.send("POST", f"{decision}/decline", {"version": 1}))


def test_a_setting_is_not_changed_for_somebody_who_left(market) -> None:
    first, second = market.two_of_operations()
    body = {"name": "grants.max_tries", "value": 9, "version": 0, "reason": "Too many calls"}
    asked = done(first.send("POST", "/setting-requests", body))
    leaves(market, first)
    path = f"/setting-requests/{asked['id']}"
    assert refusal(second.send("POST", f"{path}/approve", {"version": 1})) == (409, "asker_left")
    assert done(second.get("/settings/grants.max_tries"))["value"] == 5
    done(second.send("POST", f"{path}/decline", {"version": 1}))


def test_a_sign_in_of_this_morning_changes_no_such_setting(market) -> None:
    first, second = market.two_of_operations()
    body = {"name": "grants.max_tries", "value": 9, "version": 0, "reason": "Too many calls"}
    market.service.clock.advance(timedelta(minutes=15))
    assert refusal(first.send("POST", "/setting-requests", body)) == (403, "proof_needed")
    first = market.service.sign_in_again(first)
    asked = done(first.send("POST", "/setting-requests", body))
    path = f"/setting-requests/{asked['id']}"
    assert refusal(second.send("POST", f"{path}/approve", {"version": 1})) == (403, "proof_needed")
    done(market.service.sign_in_again(second).send("POST", f"{path}/approve", {"version": 1}))


@pytest.mark.parametrize("goes", [leaves, only_rides_now])
def test_a_task_that_somebody_had_taken_up_goes_back_to_the_others(trip, desk, goes) -> None:
    first, second = trip.support(), trip.support()
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)
    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    stranger.sync()
    item = desk.found(parcel, "bad_grant")
    path = f"/custody-exceptions/{item['id']}"
    done(first.send("POST", f"{path}/review", {"version": item["version"]}))
    seen = done(second.get(path))
    taken = second.send("POST", f"{path}/review", {"version": seen["version"]})
    assert refusal(taken) == (409, "exception_status")

    trip.sign_staff_in()
    goes(trip.market, first)
    trip.road.work()

    seen = done(second.get(path))
    assert (seen["status"], seen["reviewer_id"]) == ("open", None)
    done(second.send("POST", f"{path}/review", {"version": seen["version"]}))


def test_who_only_gives_up_another_role_keeps_what_they_took_up(trip, desk) -> None:
    market, first = trip.market, trip.support()
    given = {"full_name": "New Person", "phone": first.phone, "role": "rider"}
    ride = done(market.admin.send("POST", market.admin.members, given))
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)
    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    stranger.sync()
    path = f"/custody-exceptions/{desk.found(parcel, 'bad_grant')['id']}"
    done(first.send("POST", f"{path}/review", {"version": 1}))
    removal = {"version": ride["version"]}
    done(market.admin.send("POST", f"{market.admin.members}/{ride['id']}/remove", removal))
    trip.road.work()
    assert done(first.get(path))["status"] == "in_review"
