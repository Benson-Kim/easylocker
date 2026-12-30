"""What nobody else took part in waits on the pages of the others until one of them has seen it."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from devdb.identity import done, refusal

from app.features.identity.domain.notices import Notice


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

    assert notice["can_put_away"] is False
    for person in (admin, second):
        assert refusal(see(person, notice)) == (403, "about_yourself")
    third = service.join(admin, "operations", name="Third Person")
    [theirs] = [one for one in waiting(third)["items"] if one["id"] == notice["id"]]
    assert theirs["can_put_away"] is True
    seen = done(see(third, notice))
    assert (seen["seen_by_name"], seen["can_put_away"]) == ("Third Person", False)
    [kept] = done(second.get("/staff-notices?seen=true"))["items"]
    assert kept["id"] == notice["id"]
    assert query("SELECT count(*) FROM audit_entry WHERE action = 'staff.notice_seen'") == [(1,)]


def test_two_who_see_it_at_once_leave_one_name(service, admin, second) -> None:
    others = [service.join(admin, "operations") for _ in range(2)]
    [notice] = [one for one in waiting(second)["items"] if one["kind"] == "first_colleague"]
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda person: see(person, notice), others))
    assert sorted(answer.status_code for answer in answers) == [200, 409]


def test_an_ordinary_colleague_leaves_none_and_others_do_not_read_them(
    service, admin, second
) -> None:
    support = service.join(admin, "support")
    assert waiting(second)["waiting"] == 1
    assert refusal(support.get("/staff-notices")) == (403, "missing_permission")


@pytest.mark.parametrize("role", ["operations", "system_admin"])
def test_the_others_hear_of_everybody_who_can_agree_from_now_on(
    service, admin, second, role
) -> None:
    honest = service.join(admin, "operations")
    service.deliver_codes()
    service.phone.notices.clear()
    phone = service.new_number()
    given = service.give_staff(admin, phone, role)

    def about_them(person):
        found = [one for one in waiting(person)["items"] if one["person_id"] == given["user_id"]]
        return [(one["kind"], one["can_put_away"]) for one in found]

    assert about_them(honest) == [("new_approver", True)]
    assert about_them(second) == about_them(admin) == [("new_approver", False)]
    service.deliver_codes()
    told = {to for to, kind in service.phone.notices if kind is Notice.NEW_APPROVER}
    assert told == {honest.phone}

    email = service.set_password(phone)
    done(service.sign_in(phone).send("POST", f"/invitations/{given['id']}/accept"))
    joined = service.sign_in_staff(email, phone).act_for(admin.organisation_id)
    assert about_them(joined) == []
