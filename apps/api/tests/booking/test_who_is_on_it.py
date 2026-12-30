"""The work of a day in support: who is on what, what comes first, and what goes to a colleague."""

from datetime import timedelta
from typing import Any

import pytest
from devdb.identity import done, refusal

PATH = "/custody-exceptions"


def without_a_code(trip) -> str:
    """The shop gives it out with no code, which becomes a task without a last moment."""
    parcel = trip.at_point(trip.book())
    trip.shop.give(parcel, trip.rider.holder, "HANDOVER", grant_id=None)
    trip.shop.sync()
    trip.clock.advance(timedelta(minutes=5))
    return parcel


def with_a_locked_code(trip) -> None:
    parcel = trip.at_point(trip.book())
    for _ in range(5):
        trip.shop.enter(parcel, "000000")
    trip.shop.sync()
    trip.road.work()


def tasks(person: Any, query: str = "") -> list[Any]:
    return done(person.get(f"{PATH}?limit=100&{query}"))["items"]


def me(person: Any) -> str:
    found: str = person.session()["person"]["id"]
    return found


@pytest.fixture
def three(trip) -> list[str]:
    return [without_a_code(trip) for _ in range(3)]


def test_mine_a_colleagues_and_nobodys_are_told_apart(trip, desk, three) -> None:
    first, second = desk.person(), trip.support()
    mine, theirs, free, *_ = tasks(first)
    done(first.send("POST", f"{PATH}/{mine['id']}/review", {"version": 1}))
    done(second.send("POST", f"{PATH}/{theirs['id']}/review", {"version": 1}))
    [found] = tasks(first, f"reviewer_id={me(first)}")
    assert (found["id"], bool(found["reviewer_name"])) == (mine["id"], True)
    left = {item["id"] for item in tasks(first, "nobody_on_it=true")}
    assert free["id"] in left
    assert not {mine["id"], theirs["id"]} & left


def test_a_task_goes_to_a_colleague_with_what_they_have_to_know(trip, desk, three) -> None:
    first, second = desk.person(), trip.support()
    item = tasks(first)[0]
    done(first.send("POST", f"{PATH}/{item['id']}/review", {"version": 1}))
    people = {one["id"]: one for one in done(first.get(f"{PATH}/people"))["items"]}
    assert people[me(first)]["tasks"] == 1
    assert people[me(second)]["tasks"] == 0
    assert me(trip.market.operations) not in people

    body = {"version": 2, "to_person": me(second), "note": "The shop calls back at four"}
    given = done(first.send("POST", f"{PATH}/{item['id']}/hand-over", body))
    assert (given["status"], given["reviewer_id"]) == ("in_review", me(second))
    [note] = done(second.get(f"{PATH}/{item['id']}"))["notes"]
    assert note["text"] == "The shop calls back at four"
    assert (bool(note["by_name"]), bool(note["to_name"])) == (True, True)

    put = {"version": 3, "note": "My day is over"}
    back = done(second.send("POST", f"{PATH}/{item['id']}/put-down", put))
    assert (back["status"], back["reviewer_id"], len(back["notes"])) == ("open", None, 2)


def test_what_was_passed_up_can_be_taken(trip, desk, three) -> None:
    first, second = desk.person(), trip.support()
    item = tasks(first)[0]
    done(first.send("POST", f"{PATH}/{item['id']}/escalate", {"version": 1}))
    body = {"version": 2, "to_person": me(second), "note": "I take it"}
    taken = done(second.send("POST", f"{PATH}/{item['id']}/hand-over", body))
    assert (taken["status"], taken["reviewer_id"]) == ("in_review", me(second))


def test_who_cannot_be_given_a_task(trip, desk, three, query) -> None:
    first = desk.person()
    item = tasks(first)[0]
    step = f"{PATH}/{item['id']}/hand-over"
    body = {"version": 1, "note": "For you", "to_person": me(trip.market.operations)}
    assert refusal(first.send("POST", step, body)) == (404, "colleague_not_found")
    assert trip.market.operations.send("POST", step, body).status_code == 403
    assert trip.market.service.sign_in_again(trip.seller).get(f"{PATH}/counts").status_code == 403
    mine = {**body, "to_person": me(first)}
    done(first.send("POST", step, mine))
    again = {**mine, "version": 2}
    assert refusal(first.send("POST", step, again)) == (409, "already_theirs")
    assert refusal(first.send("POST", step, mine))[0] == 409
    numbers = {**again, "note": "Call her on 0712 345 678"}
    assert refusal(first.send("POST", step, numbers))[1] == "number_in_text"
    [[count]] = query("SELECT count(*) FROM custody_exception_note")
    assert count == 1


def test_all_are_counted_and_the_late_ones_apart(trip, desk, three) -> None:
    for _ in range(3):
        with_a_locked_code(trip)
    first = desk.person()
    lines = {
        (one["kind"], one["status"]): one for one in done(first.get(f"{PATH}/counts"))["items"]
    }
    assert sum(line["count"] for line in lines.values()) == len(tasks(first))
    locked = lines["code_locked", "open"]
    assert (locked["count"], locked["overdue"], locked["nobody_on_it"]) == (3, 0, 3)
    trip.clock.advance(timedelta(hours=2))
    first = desk.person()
    [late] = [
        one for one in done(first.get(f"{PATH}/counts"))["items"] if one["kind"] == "code_locked"
    ]
    assert late["overdue"] == 3


def test_what_has_to_be_decided_first_comes_first(trip, desk, three) -> None:
    """A locked code has an hour, and those that are older have a day."""
    with_a_locked_code(trip)
    first = desk.person()
    everything = tasks(first)
    order: list[str] = []
    cursor = ""
    while True:
        page = done(first.get(f"{PATH}?sort=due&limit=2{cursor}"))
        order += [item["id"] for item in page["items"]]
        if page["next_cursor"] is None:
            break
        cursor = f"&cursor={page['next_cursor']}"
    kinds = {item["id"]: item["kind"] for item in everything}
    assert kinds[order[0]] == "code_locked"
    assert sorted(order) == sorted(kinds)
