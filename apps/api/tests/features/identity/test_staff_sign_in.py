"""Platform staff need their password and a code together."""

import pytest
from devdb.identity import (
    ADMIN_EMAIL,
    ADMIN_PHONE,
    GOOD_PASSWORD,
    Person,
    done,
    refusal,
)

SESSIONS = "SELECT count(*) FROM session"


def test_neither_a_code_nor_a_password_alone_opens_a_staff_session(service, query) -> None:
    code = service.code_for(ADMIN_PHONE)
    assert refusal(service.try_code(ADMIN_PHONE, code)) == (401, "password_needed")
    assert refusal(service.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == (401, "code_needed")
    assert query(SESSIONS) == [(0,)]
    spent = service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=code)
    assert refusal(spent) == (401, "sign_in_failed")


@pytest.mark.parametrize("role", ["operations", "support", "finance", "maintenance"])
def test_every_staff_role_needs_both(service, admin, role) -> None:
    person = service.join(admin, role)
    code = service.code_for(person.phone)
    assert refusal(service.try_code(person.phone, code)) == (401, "password_needed")
    answer = service.try_password(person.email, GOOD_PASSWORD)
    assert refusal(answer) == (401, "code_needed")


def test_a_password_and_a_code_together_open_one(service) -> None:
    admin = service.sign_in_staff(ADMIN_EMAIL, ADMIN_PHONE)
    assert "users.manage" in admin.session()["permissions"]


def test_a_wrong_password_says_nothing_about_the_second_proof(service) -> None:
    code = service.code_for(ADMIN_PHONE)
    for sent in (None, code):
        answer = service.try_password(ADMIN_EMAIL, "wrong", code=sent)
        assert refusal(answer) == (401, "sign_in_failed")
    done(service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=code))


def test_a_wrong_code_with_the_right_password_is_counted(service, query) -> None:
    code = service.staff_code(ADMIN_EMAIL)
    for _ in range(5):
        wrong = f"{(int(code) + 1) % 1_000_000:06d}"
        answer = service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=wrong)
        assert refusal(answer) == (401, "sign_in_failed")
    answer = service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=code)
    assert refusal(answer) == (401, "sign_in_failed")
    assert query("SELECT attempts FROM login_code") == [(5,)]


def test_others_still_sign_in_with_one_proof(service, member) -> None:
    done(service.try_code(member.phone, service.code_for(member.phone)))
    done(service.try_password(member.email, GOOD_PASSWORD))


def invite(admin, phone: str, role: str):
    body = {"full_name": "New Hire", "phone": phone, "role": role}
    return admin.send("POST", admin.members, body)


def test_accepting_a_staff_role_gives_nothing_to_a_session_with_one_proof(
    service, admin, member
) -> None:
    by_password = Person(
        service, member.phone, done(service.try_password(member.email, GOOD_PASSWORD))["token"]
    )
    by_code = service.sign_in(member.phone)
    invited = done(invite(admin, member.phone, "operations"))
    done(by_code.send("POST", f"/invitations/{invited['id']}/accept"))
    for person in (by_code, by_password):
        person.act_for(admin.organisation_id)
        assert person.session()["permissions"] == []
        assert person.get(admin.organisation).status_code == 403
    both = service.sign_in_staff(member.email, member.phone).act_for(admin.organisation_id)
    assert "users.manage" in both.session()["permissions"]


def test_a_staff_role_needs_a_password_first(service, admin) -> None:
    phone = service.new_number()
    invited = done(invite(admin, phone, "support"))
    person = service.sign_in(phone)
    accept = f"/invitations/{invited['id']}/accept"
    assert refusal(person.send("POST", accept)) == (409, "password_needed")
    service.set_password(phone)
    done(service.sign_in(phone).send("POST", accept))


def test_a_rider_without_a_password_cannot_be_made_staff(service, admin) -> None:
    rider = service.join(admin, "rider")
    (held,) = [
        item for item in done(admin.get(admin.members))["items"] if item["phone"] == rider.phone
    ]
    path = f"{admin.members}/{held['id']}/role"
    change = admin.send("PUT", path, {"version": held["version"], "role": "support"})
    assert refusal(change) == (409, "password_needed")
    assert refusal(invite(admin, rider.phone, "support")) == (409, "password_needed")


def test_a_phone_alone_cannot_replace_a_staff_password(service, admin, member) -> None:
    by_code = service.sign_in(member.phone)
    invited = done(invite(admin, member.phone, "finance"))
    done(by_code.send("POST", f"/invitations/{invited['id']}/accept"))
    body = {"email": member.email, "new_password": "a different long one"}
    refused = by_code.send("PUT", "/account/password-sign-in", body)
    assert refusal(refused) == (403, "proof_needed")
    body["current_password"] = GOOD_PASSWORD
    done(by_code.send("PUT", "/account/password-sign-in", body))


def test_a_forgotten_staff_password_is_replaced_by_leaving_and_returning(service, admin) -> None:
    clerk = service.join(admin, "operations")
    (held,) = [
        item for item in done(admin.get(admin.members))["items"] if item["phone"] == clerk.phone
    ]
    removal = {"version": held["version"]}
    done(admin.send("POST", f"{admin.members}/{held['id']}/remove", removal))
    service.set_password(clerk.phone)
    invited = done(invite(admin, clerk.phone, "operations"))
    done(service.sign_in(clerk.phone).send("POST", f"/invitations/{invited['id']}/accept"))
    service.sign_in_staff(clerk.email, clerk.phone)
