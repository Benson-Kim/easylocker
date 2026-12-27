from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.clock import moment
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, Person, done, refusal

NOT_SIGNED_IN = (401, "unauthenticated")
NEW_PASSWORD = "a different long one"  # noqa: S105
WRONG = "wrong"


def set_password(person, **changes):
    body = {"email": ADMIN_EMAIL, "new_password": NEW_PASSWORD, **changes}
    return person.send("PUT", "/account/password-sign-in", body)


def test_the_session_lists_every_role_and_what_they_add_up_to(service, admin, seller) -> None:
    helper = service.join(seller, "seller_staff")
    member = {"full_name": "Helper", "phone": helper.phone, "role": "rider"}
    assert done(seller.send("POST", seller.members, member))["status"] == "active"

    session = helper.session()
    (held,) = session["organisations"]
    assert held["roles"] == ["seller_staff", "rider"]
    assert session["active_organisation_id"] == seller.organisation_id
    assert "parcels.book" in session["permissions"]
    assert "users.manage" not in session["permissions"]
    assert session["as_of"]


def test_a_person_switches_between_organisations(service, admin, seller, rival) -> None:
    both = service.join(seller, "seller_admin")
    done(
        rival.send(
            "POST",
            rival.members,
            {"full_name": "Both", "phone": both.phone, "role": "seller_staff"},
        )
    )
    (invitation,) = both.session()["invitations"]
    assert refusal(
        both.send("PUT", "/session/organisation", {"organisation_id": rival.organisation_id})
    ) == (404, "not_a_member")
    done(both.send("POST", f"/invitations/{invitation['id']}/accept"))

    assert "users.manage" in both.session()["permissions"]
    switched = done(
        both.send("PUT", "/session/organisation", {"organisation_id": rival.organisation_id})
    )
    assert switched["active_organisation_id"] == rival.organisation_id
    assert "users.manage" not in switched["permissions"]
    assert switched["permissions"] == both.session()["permissions"]
    assert refusal(both.get(seller.organisation)) == (404, "not_found")
    assert len(switched["organisations"]) == 2


def test_nobody_switches_to_an_organisation_they_are_not_in(seller, rival) -> None:
    for organisation_id in (rival.organisation_id, str(uuid4())):
        body = {"organisation_id": organisation_id}
        assert refusal(seller.send("PUT", "/session/organisation", body)) == (404, "not_a_member")


def test_a_repeated_switch_shows_the_session_as_it_is_now(seller) -> None:
    key, body = uuid4().hex, {"organisation_id": seller.organisation_id}
    first = seller.send("PUT", "/session/organisation", body, key=key)
    repeat = seller.send("PUT", "/session/organisation", body, key=key)
    assert repeat.headers["Idempotency-Replayed"] == "true"
    assert done(first) == done(repeat)


def test_signing_out_ends_only_this_session(service, admin) -> None:
    other = service.administrator()
    assert done(admin.send("POST", "/session/sign-out")) == {"sign_ins_ended": 1}
    assert refusal(admin.get("/session")) == NOT_SIGNED_IN
    other.session()


def test_signing_out_everywhere_ends_every_session(service, admin, seller, member) -> None:
    others = [
        Person(
            service, member.phone, done(service.try_password(member.email, GOOD_PASSWORD))["token"]
        ),
        service.sign_in(member.phone),
    ]
    assert done(member.send("POST", "/session/sign-out-everywhere")) == {"sign_ins_ended": 3}
    for person in (member, *others):
        assert refusal(person.get("/session")) == NOT_SIGNED_IN
    seller.session()


def ends_after(service, person, length: timedelta) -> None:
    ends = person.session()["expires_at"]
    assert moment(ends) == service.clock.now() + length
    service.clock.advance(length - timedelta(seconds=1))
    person.session()
    service.clock.advance(timedelta(seconds=1))
    assert refusal(person.get("/session")) == NOT_SIGNED_IN
    assert refusal(person.send("POST", "/session/sign-out")) == NOT_SIGNED_IN


@pytest.mark.parametrize(
    "role", ["system_admin", "operations", "support", "finance", "maintenance"]
)
def test_staff_stay_signed_in_for_a_working_day(service, admin, role) -> None:
    ends_after(service, service.join(admin, role), timedelta(hours=12))


def test_sellers_stay_signed_in_for_a_week(service, seller) -> None:
    colleague = service.join(seller, "seller_staff")
    ends_after(service, service.sign_in(colleague.phone), timedelta(days=7))


def test_a_rider_stays_signed_in_for_a_month(service, admin) -> None:
    rider = service.join(admin, "rider")
    ends_after(service, service.sign_in(rider.phone), timedelta(days=30))


def test_someone_who_has_no_role_yet_stays_signed_in_for_a_week(service, seller) -> None:
    phone = service.new_number()
    body = {"full_name": "Helper", "phone": phone, "role": "seller_staff"}
    assert done(seller.send("POST", seller.members, body))["status"] == "invited"
    ends_after(service, service.sign_in(phone), timedelta(days=7))


def test_a_role_given_later_shortens_the_session(service, admin, seller) -> None:
    rider = service.sign_in(service.join(admin, "rider").phone)
    service.clock.advance(timedelta(days=6))
    seller = service.sign_in(seller.phone).act_for(seller.organisation_id)
    body = {"full_name": "Helper", "phone": rider.phone, "role": "seller_staff"}
    done(seller.send("POST", seller.members, body))
    [invited] = rider.session()["invitations"]
    done(rider.send("POST", f"/invitations/{invited['id']}/accept"))
    rider.act_for(seller.organisation_id)

    assert rider.session()["permissions"]
    service.clock.advance(timedelta(days=1))
    assert refusal(rider.get("/session")) == NOT_SIGNED_IN


def test_only_the_exact_token_is_accepted(service, admin) -> None:
    for header in (
        "",
        "Bearer",
        "Bearer ",
        "Bearer wrong",
        f"Basic {admin.token}",
        admin.token,
        f"Bearer {admin.token}x",
        f"Bearer {admin.token} {admin.token}",
        "Bearer é",
    ):
        headers = {b"Authorization": header.encode("latin-1")}
        response = service.client.get("/session", headers=headers)
        assert refusal(response) == NOT_SIGNED_IN, header
    assert refusal(service.client.get("/session")) == NOT_SIGNED_IN
    admin.session()


def test_a_token_in_the_address_is_not_accepted(service, admin) -> None:
    for name in ("token", "access_token", "authorization"):
        response = service.client.get("/session", params={name: admin.token})
        assert refusal(response) == NOT_SIGNED_IN


def test_a_changed_password_ends_every_session(service, admin) -> None:
    other = service.administrator()
    assert done(set_password(admin, current_password=GOOD_PASSWORD)) == {"sign_ins_ended": 2}
    for person in (admin, other):
        assert refusal(person.get("/session")) == NOT_SIGNED_IN
    assert refusal(service.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == (401, "sign_in_failed")
    service.sign_in_staff(ADMIN_EMAIL, ADMIN_PHONE, NEW_PASSWORD)


def test_a_password_session_alone_cannot_replace_the_password(service, admin) -> None:
    assert refusal(set_password(admin)) == (403, "proof_needed")
    admin.session()


def test_a_forgotten_password_is_replaced_after_a_code_sign_in(service, member) -> None:
    person = service.sign_in(member.phone)
    service.clock.advance(timedelta(minutes=14))
    done(set_password(person, email=member.email))
    done(service.try_password(member.email, NEW_PASSWORD))


def test_a_code_sign_in_proves_the_phone_for_a_short_time(service, member) -> None:
    person = service.sign_in(member.phone)
    service.clock.advance(timedelta(minutes=15))
    assert refusal(set_password(person, email=member.email)) == (403, "proof_needed")


@pytest.mark.parametrize(
    "password", ["short", "aaaaaaaaaaaaaaaa", "root-root-Root9", "x" * 129, "abababababababab"]
)
def test_weak_passwords_are_refused(service, admin, password) -> None:
    response = set_password(admin, new_password=password, current_password=GOOD_PASSWORD)
    assert response.status_code == 422
    assert password not in response.text
    admin.session()


def test_account_changes_take_no_other_fields(admin) -> None:
    for field in ("status", "failed_logins", "user_id", "role", "phone"):
        response = set_password(admin, current_password=GOOD_PASSWORD, **{field: "active"})
        assert response.status_code == 422, field
