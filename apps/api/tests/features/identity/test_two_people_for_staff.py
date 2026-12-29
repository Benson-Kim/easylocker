"""Nobody gives themselves a role with the platform, and nobody gives one to others alone."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from devdb.identity import done, moment, refusal

FOR_ME = (403, "not_for_yourself")
SECOND = (409, "second_person_needed")
APART = (409, "roles_kept_apart")
PROOF = (403, "proof_needed")
ENDED = (409, "invitation_ended")


def direct(admin, phone, role):
    body = {"full_name": "Asha", "phone": phone, "role": role}
    return admin.send("POST", admin.members, body)


def ask(admin, role, about=None, reason="We need more people", **person):
    about = about or {"full_name": "Asha", **person}
    body = {"organisation_id": admin.organisation_id, "role": role, "reason": reason, **about}
    return admin.send("POST", "/staff-requests", body)


def decide(person, asked, step="approve", version=1):
    return person.send("POST", f"/staff-requests/{asked['id']}/{step}", {"version": version})


def held_by(admin, person, role=None):
    listed = done(admin.get(f"{admin.members}?limit=100"))["items"]
    mine = [item for item in listed if item["phone"] == person.phone]
    return next(item for item in mine if role is None or item["role"] == role)


def change(admin, held, role):
    path = f"{admin.members}/{held['id']}/role"
    return admin.send("PUT", path, {"version": held["version"], "role": role})


def member(held):
    return {"member": {"id": held["id"], "version": held["version"]}}


def remove(admin, held):
    path = f"{admin.members}/{held['id']}/remove"
    return admin.send("POST", path, {"version": held["version"]})


def roles(query, phone):
    rows = query(
        "SELECT r.key FROM organisation_member m JOIN role r ON r.id = m.role_id"  # noqa: S608
        f""" JOIN "user" u ON u.id = m.user_id WHERE u.phone = '{phone}' AND m.status = 'active'"""
    )
    return sorted(key for (key,) in rows)


@pytest.fixture
def second(service, admin):
    """The first colleague, whom the administrator brought in alone."""
    return service.join(admin, "operations")


@pytest.mark.parametrize("role", ["operations", "support", "system_admin", "rider"])
def test_nobody_gives_themselves_a_role(service, admin, query, role) -> None:
    assert refusal(direct(admin, admin.phone, role)) == FOR_ME
    second = service.join(admin, "operations")
    mine = held_by(admin, admin)
    assert refusal(direct(admin, admin.phone, role))[1] in ("not_for_yourself",)
    assert refusal(change(admin, mine, role)) == FOR_ME
    if role != "rider":
        assert refusal(ask(admin, role, phone=admin.phone)) == FOR_ME
        assert refusal(ask(admin, role, member(mine))) == FOR_ME
        asked = done(ask(admin, role, phone=second.phone)) if role == "support" else None
        if asked:
            assert refusal(decide(second, asked)) == FOR_ME
    assert roles(query, admin.phone) == ["system_admin"]
    assert roles(query, second.phone) == ["operations"]


def test_one_person_is_not_both_administrator_and_operations(service, admin, second) -> None:
    other = service.join(admin, "system_admin")
    assert refusal(ask(admin, "system_admin", phone=second.phone)) == APART
    assert refusal(ask(admin, "operations", phone=other.phone)) == APART
    done(decide(second, done(ask(admin, "operations", member(held_by(admin, other))))))
    assert held_by(admin, other)["role"] == "operations"


def test_two_invitations_do_not_make_one_person_both(service, admin, second, query) -> None:
    phone = service.new_number()
    waiting = [service.give_staff(admin, phone, role) for role in ("operations", "system_admin")]
    service.set_password(phone)
    person = service.sign_in(phone)
    with ThreadPoolExecutor(2) as pool:
        answers = pool.map(
            lambda one: person.send("POST", f"/invitations/{one['id']}/accept").status_code, waiting
        )
        assert sorted(answers) == [200, 409]
    assert len(roles(query, phone)) == 1


def test_the_first_administrator_brings_in_one_person_alone(service, admin, query) -> None:
    support, clerk, third = (service.new_number() for _ in range(3))
    assert refusal(direct(admin, support, "support")) == (409, "approver_first")
    invited = done(direct(admin, clerk, "operations"))
    assert refusal(direct(admin, third, "operations")) == SECOND
    assert refusal(direct(admin, third, "support")) == SECOND

    done(remove(admin, invited))
    done(direct(admin, third, "system_admin"))
    kept = query("SELECT status, requested_by IS NULL FROM staff_request ORDER BY created_at")
    assert kept == [("alone", False)] * 2


def test_two_first_colleagues_at_once_leave_one(service, admin) -> None:
    phones = [service.new_number() for _ in range(4)]
    with ThreadPoolExecutor(4) as pool:
        answers = pool.map(lambda phone: direct(admin, phone, "operations").status_code, phones)
        assert sorted(answers) == [201, 409, 409, 409]


def test_it_does_not_start_again_when_the_second_one_leaves(service, admin, second) -> None:
    done(remove(admin, held_by(admin, second)))
    assert refusal(direct(admin, service.new_number(), "operations")) == SECOND


def test_a_role_is_given_when_a_second_person_agrees(service, admin, second, query) -> None:
    phone = service.new_number()
    for alone in (direct(admin, phone, "support"),):
        assert refusal(alone) == SECOND
    asked = done(ask(admin, "support", phone=phone))
    assert refusal(decide(admin, asked)) == (403, "second_person_needed")

    seen = done(second.get(f"/staff-requests/{asked['id']}"))
    assert (seen["full_name"], seen["phone"], seen["role"], seen["present_roles"]) == (
        "Asha",
        phone,
        "support",
        [],
    )
    assert (seen["requested_by_name"], seen["reason"]) == ("Root Admin", "We need more people")

    given = done(decide(second, asked))
    assert (given["status"], given["decided_by_name"]) == ("approved", "New Person")
    service.set_password(phone)
    person = service.sign_in(phone)
    done(person.send("POST", f"/invitations/{given['member_id']}/accept"))
    assert roles(query, phone) == ["support"]
    assert refusal(decide(second, asked, version=2)) == (409, "request_closed")


def test_a_change_of_role_takes_two_and_taking_one_away_takes_one(service, admin, second) -> None:
    clerk = service.join(admin, "support")
    held = held_by(admin, clerk)
    assert refusal(change(admin, held, "finance")) == SECOND
    asked = done(ask(admin, "finance", member(held)))
    assert asked["present_roles"] == ["support"]
    done(decide(second, asked))
    held = held_by(admin, clerk)
    assert held["role"] == "finance"
    done(change(admin, held, "rider"))


def test_a_change_of_role_to_operations_is_told_too(service, admin, second) -> None:
    honest, clerk = service.join(admin, "operations"), service.join(admin, "support")

    def waiting():
        return done(honest.get("/staff-notices?seen=false"))["waiting"]

    before = waiting()
    held = held_by(admin, clerk)
    asked = done(ask(admin, "operations", member(held)))
    done(decide(second, asked))
    assert waiting() == before + 1
    held = held_by(admin, clerk)
    done(decide(second, done(ask(admin, "finance", member(held)))))
    assert waiting() == before + 1


def test_the_role_that_was_seen_is_the_one_that_changes(service, admin, second) -> None:
    clerk = service.join(admin, "support")
    held = held_by(admin, clerk)
    asked = done(ask(admin, "finance", member(held)))
    done(change(admin, held, "rider"))
    assert refusal(decide(second, asked)) == (409, "stale_version")


def test_one_request_about_a_person_at_a_time_and_not_for_ever(service, admin, second) -> None:
    phone = service.new_number()
    asked = done(ask(admin, "support", phone=phone))
    assert refusal(ask(admin, "finance", phone=phone)) == (409, "staff_already_requested")
    service.clock.advance(timedelta(hours=72))
    admin, second = service.sign_in_again(admin), service.sign_in_again(second)
    assert refusal(decide(second, asked)) == (409, "approval_expired")
    again = done(ask(admin, "finance", phone=phone))
    done(decide(second, again, "decline"))
    statuses = [item["status"] for item in done(admin.get("/staff-requests"))["items"]]
    assert sorted(statuses) == ["alone", "declined", "lapsed"]


def test_nothing_is_given_for_somebody_who_left(service, admin, second) -> None:
    other = service.join(admin, "system_admin")
    asked = done(ask(other, "support", phone=service.new_number()))
    done(remove(admin, held_by(admin, other)))
    assert refusal(decide(second, asked)) == (409, "asker_left")


@pytest.mark.parametrize("role", ["support", "finance", "maintenance"])
def test_only_administrators_ask_and_only_two_roles_agree(service, admin, second, role) -> None:
    other = service.join(admin, role)
    asked = done(ask(admin, "support", phone=service.new_number()))
    assert refusal(ask(other, "support", phone=service.new_number())) == (403, "missing_permission")
    assert refusal(ask(second, "support", phone=service.new_number())) == (
        403,
        "missing_permission",
    )
    assert refusal(decide(other, asked)) == (403, "missing_permission")
    assert other.get("/staff-requests").status_code == other.get("/staff").status_code == 403


def test_what_is_no_staff_role_or_no_staff_is_refused(service, admin, second, seller) -> None:
    phone = service.new_number()
    assert refusal(ask(admin, "rider", phone=phone)) == (409, "one_is_enough")
    assert ask(admin, "support", {"full_name": "No phone"}).status_code == 422
    assert ask(admin, "support", {}).status_code in (409, 422)
    body = {"organisation_id": seller.organisation_id, "role": "support", "reason": "Helps out"}
    elsewhere = admin.send("POST", "/staff-requests", body | {"full_name": "A", "phone": phone})
    assert refusal(elsewhere) == (404, "not_found")


def test_every_one_of_these_needs_a_fresh_sign_in(service, admin, second) -> None:
    phone, clerk = service.new_number(), service.join(admin, "support")
    asked = done(ask(admin, "support", phone=phone))
    held = held_by(admin, clerk)
    service.clock.advance(timedelta(minutes=15))
    assert refusal(direct(admin, service.new_number(), "support")) == PROOF
    assert refusal(change(admin, held, "rider")) == PROOF
    assert refusal(ask(admin, "support", phone=service.new_number())) == PROOF
    assert refusal(decide(second, asked)) == PROOF
    assert refusal(remove(admin, held)) == PROOF
    assert held_by(admin, clerk)["status"] == "active"
    done(remove(service.sign_in_again(admin), held))
    done(direct(admin, service.new_number(), "rider"))
    done(decide(service.sign_in_again(second), asked))


def test_an_invitation_that_one_person_sent_before_is_not_enough(service, admin, query) -> None:
    phone = service.new_number()
    invited = service.give_staff(admin, phone, "support")
    query(
        f"DELETE FROM staff_request WHERE member_id = '{invited['id']}' RETURNING id"  # noqa: S608
    )
    service.set_password(phone)
    person = service.sign_in(phone)
    path = f"/invitations/{invited['id']}/accept"
    assert refusal(person.send("POST", path)) == SECOND
    service.give_staff(admin, phone, "support")
    done(person.send("POST", path))


def accept(service, phone, given):
    person = service.sign_in(phone)
    return person.send("POST", f"/invitations/{given['id']}/accept")


def test_an_invitation_ends_after_a_week_and_is_easily_given_again(service, admin, second) -> None:
    phone = service.new_number()
    given = service.give_staff(admin, phone, "support")
    service.set_password(phone)
    ends = service.clock.now() + timedelta(days=7)
    assert moment(given["invitation_ends_at"]) == ends
    service.clock.advance(timedelta(days=7) - timedelta(seconds=1))
    assert len(service.sign_in(phone).session()["invitations"]) == 1
    service.clock.advance(timedelta(seconds=1))
    assert service.sign_in(phone).session()["invitations"] == []
    assert refusal(accept(service, phone, given)) == ENDED

    admin = service.sign_in_again(admin)
    again = service.give_staff(admin, phone, "support")
    assert again["id"] == given["id"]
    assert moment(again["invitation_ends_at"]) == service.clock.now() + timedelta(days=7)
    done(accept(service, phone, again))
    listed = done(admin.get(f"{admin.members}?limit=100"))["items"]
    [joined] = [item for item in listed if item["phone"] == phone]
    assert (joined["status"], joined["invitation_ends_at"]) == ("active", None)


@pytest.mark.parametrize("gone", ["asker", "approver"])
def test_an_invitation_ends_when_somebody_behind_it_leaves(service, admin, second, gone) -> None:
    other, third = service.join(admin, "system_admin"), service.join(admin, "operations")
    phone = service.new_number()
    given = done(decide(third, done(ask(other, "support", phone=phone))))
    given = {"id": given["member_id"]}
    service.set_password(phone)
    done(remove(admin, held_by(admin, other if gone == "asker" else third)))
    assert refusal(accept(service, phone, given)) == ENDED
    service.clock.advance(timedelta(seconds=1))
    done(decide(second, done(ask(admin, "support", phone=phone))))
    done(accept(service, phone, given))


def test_a_seller_invites_again_after_a_week(service, seller) -> None:
    body = {"full_name": "Asha", "phone": service.new_number(), "role": "seller_staff"}
    invited = done(seller.send("POST", seller.members, body))
    assert refusal(seller.send("POST", seller.members, body)) == (409, "already_a_member")
    service.clock.advance(timedelta(days=7))
    seller = service.sign_in_again(seller)
    assert refusal(accept(service, body["phone"], invited)) == ENDED
    done(seller.send("POST", seller.members, body))
    done(accept(service, body["phone"], invited))


def test_the_trail_of_a_request_has_no_phone_and_no_typed_reason(service, admin, second, query):
    phone = service.new_number()
    done(decide(second, done(ask(admin, "support", phone=phone, reason="Zawadi told me"))))
    kept = query("SELECT snapshot::text FROM audit_entry WHERE action LIKE 'staff.%'")
    kept += query("SELECT payload::text FROM outbox")
    assert kept
    assert not any(phone in text or "Zawadi" in text for (text,) in kept)


def test_the_list_of_people(service, admin, second) -> None:
    clerk = service.join(admin, "support", name="Njeri 100% Real")
    phone = service.new_number()
    service.give_staff(admin, phone, "finance", "Otieno Invited")
    gone = service.join(admin, "maintenance", name="Baraka Gone")
    done(remove(admin, held_by(admin, gone)))
    service.join(admin, "rider", name="Only Rides")

    def names(query=""):
        return {item["full_name"] for item in done(second.get(f"/staff{query}"))["items"]}

    assert names() == {"Root Admin", "New Person", "Njeri 100% Real", "Otieno Invited"}
    assert names("?state=left") == {"Baraka Gone"}
    assert names("?state=invited") == {"Otieno Invited"}
    assert names("?role=support") == {"Njeri 100% Real"}
    assert names("?search=100%25") == {"Njeri 100% Real"}
    assert names("?search=otieno") == {"Otieno Invited"}
    for number in (clerk.phone[-4:], clerk.phone[4:], f"0{clerk.phone[4:]}"):
        assert names(f"?search={number}") == {"Njeri 100% Real"}
    assert names("?search=%25%25") == set()

    first = done(admin.get("/staff?limit=3"))
    rest = done(admin.get(f"/staff?limit=3&cursor={first['next_cursor']}"))
    assert (len(first["items"]), len(rest["items"]), rest["next_cursor"]) == (3, 1, None)

    [found] = done(admin.get("/staff?role=support"))["items"]
    held = held_by(admin, clerk)
    assert found["state"] == "active"
    assert found["last_sign_in_at"] is not None
    assert [(one["member_id"], one["version"]) for one in found["roles"]] == [
        (held["id"], held["version"])
    ]
    [waiting] = done(admin.get("/staff?state=invited"))["items"]
    assert (waiting["phone"], waiting["last_sign_in_at"]) == (phone, None)


def test_who_did_what_to_whom(service, admin, second) -> None:
    clerk = service.join(admin, "support")
    held = held_by(admin, clerk)
    path = f"{admin.members}/{held['id']}/remove"
    service.clock.advance(timedelta(minutes=1))
    done(admin.send("POST", path, {"version": held["version"], "reason": "Moved to Kisumu"}))
    service.clock.advance(timedelta(minutes=1))
    person = done(admin.get("/staff?state=left"))["items"][0]["id"]
    steps = done(second.get(f"/staff/{person}/history"))["items"]
    assert [(one["action"], one["by_role"]) for one in steps][:1] == [
        ("member.removed", "system_admin")
    ]
    assert {one["action"] for one in steps} == {
        "member.invited",
        "member.invitation_accepted",
        "member.removed",
    }
    assert (steps[0]["by_name"], steps[0]["reason"]) == ("Root Admin", "Moved to Kisumu")
    stranger = service.join(admin, "rider").session()["person"]["id"]
    assert refusal(admin.get(f"/staff/{stranger}/history")) == (404, "not_found")


def test_who_has_both_roles_from_before_is_listed(service, admin, second, database) -> None:
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(
            "INSERT INTO organisation_member (id, organisation_id, organisation_kind, user_id,"
            " role_id, status, version, created_at, updated_at)"
            " SELECT gen_random_uuid(), m.organisation_id, 'operator', m.user_id,"
            " (SELECT id FROM role WHERE key = 'system_admin'), 'active', 1, now(), now()"
            """ FROM organisation_member m JOIN "user" u ON u.id = m.user_id"""
            " WHERE u.phone = %s",
            (second.phone,),
        )
    [found] = done(admin.get("/staff-conflicts"))["items"]
    assert {one["role"] for one in found["staff_roles"]} == {"operations", "system_admin"}
    assert found["organisations"] == []
    one = next(item for item in found["staff_roles"] if item["role"] == "operations")
    path = f"{admin.members}/{one['member_id']}/remove"
    done(admin.send("POST", path, {"version": one["version"]}))
    assert done(admin.get("/staff-conflicts"))["items"] == []
