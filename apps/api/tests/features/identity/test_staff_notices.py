"""What nobody else took part in waits on the pages of the others until one of them has seen it."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from devdb.identity import done, refusal


def see(person, notice, version=1):
    return person.send("POST", f"/staff-notices/{notice['id']}/seen", {"version": version})


def waiting(person):
    return done(person.get("/staff-notices?seen=false"))


@pytest.fixture
def second(service, admin):
    return service.join(admin, "operations")


def test_the_first_colleague_hears_that_they_came_in_alone(service, admin, second, query) -> None:
    assert waiting(admin)["waiting"] == 0
    page = waiting(second)
    [notice] = page["items"]
    assert (page["waiting"], notice["kind"], notice["person_name"]) == (
        1,
        "first_colleague",
        "Root Admin",
    )
    request = done(second.get(f"/staff-requests/{notice['request_id']}"))
    assert (request["status"], request["role"]) == ("alone", "operations")

    assert refusal(see(admin, notice)) == (403, "about_yourself")
    seen = done(see(second, notice))
    assert seen["seen_by_name"] == "New Person"
    assert waiting(second)["waiting"] == 0
    [kept] = done(second.get("/staff-notices?seen=true"))["items"]
    assert kept["id"] == notice["id"]
    assert query("SELECT count(*) FROM audit_entry WHERE action = 'staff.notice_seen'") == [(1,)]


def test_two_who_see_it_at_once_leave_one_name(service, admin, second) -> None:
    third = service.join(admin, "operations")
    [notice] = waiting(second)["items"]
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda person: see(person, notice), (second, third)))
    assert sorted(answer.status_code for answer in answers) == [200, 409]


def test_an_ordinary_colleague_leaves_none_and_others_do_not_read_them(
    service, admin, second
) -> None:
    support = service.join(admin, "support")
    assert waiting(second)["waiting"] == 1
    assert refusal(support.get("/staff-notices")) == (403, "missing_permission")
