"""Guards whose loss would not show in any answer to a single, well-behaved request."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, done, refusal
from sqlalchemy import event

from app.features.identity.adapters.authentication import SessionAuthenticator
from app.features.identity.commands.sign_in import PasswordCheck

TOGETHER = 8
SIGN_IN_AGAIN = (409, "sign_in_again")


def at_once(attempt) -> list[int]:
    with ThreadPoolExecutor(TOGETHER) as pool:
        answers = [pool.submit(attempt) for _ in range(TOGETHER)]
        return sorted(answer.result().status_code for answer in answers)


def test_one_code_opens_one_session(service, member, query) -> None:
    code = service.code_for(member.phone)
    by_code = "SELECT count(*) FROM session WHERE method = 'code'"
    ((before,),) = query(by_code)
    assert at_once(lambda: service.try_code(member.phone, code)) == [200] + [401] * 7
    assert query(by_code) == [(before + 1,)]


def test_one_code_with_a_password_opens_one_session(service, query) -> None:
    code = service.staff_code(ADMIN_EMAIL)
    answers = at_once(lambda: service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=code))
    assert answers == [200] + [401] * 7
    assert query("SELECT count(*) FROM session") == [(1,)]


def test_wrong_tries_made_together_are_all_counted(service, member, query) -> None:
    code = service.code_for(member.phone)
    wrong = f"{(int(code) + 1) % 1_000_000:06d}"
    assert at_once(lambda: service.try_code(member.phone, wrong)) == [401] * 8
    assert query("SELECT attempts FROM login_code WHERE consumed_at IS NULL") == [(5,)]


@pytest.mark.parametrize("way", ["code", "password and code"])
def test_a_sign_in_locks_the_person_and_the_code(service, member, way) -> None:
    locked = []

    def note(connection, cursor, statement, *_):
        if "FOR UPDATE" in statement:
            locked.extend(name for name in ('FROM "user"', "FROM login_code") if name in statement)

    if way == "code":
        code = service.code_for(member.phone)
        attempt = lambda: service.try_code(member.phone, code)  # noqa: E731
    else:
        code = service.staff_code(ADMIN_EMAIL)
        attempt = lambda: service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=code)  # noqa: E731
    event.listen(service.kernel.engine, "before_cursor_execute", note)
    try:
        done(attempt())
    finally:
        event.remove(service.kernel.engine, "before_cursor_execute", note)
    assert locked == ['FROM "user"', "FROM login_code"]


def entries(query, subject_id: str) -> list[tuple]:
    return query(
        "SELECT action, actor_id::text, snapshot->>'role', snapshot->>'status' FROM audit_entry"  # noqa: S608
        f" WHERE subject_id = '{subject_id}' ORDER BY subject_version"
    )


def test_every_change_to_a_member_is_recorded_with_who_made_it(service, seller, query) -> None:
    phone = service.new_number()
    body = {"full_name": "Helper", "phone": phone, "role": "seller_staff"}
    invited = done(seller.send("POST", seller.members, body))
    helper = service.sign_in(phone)
    done(helper.send("POST", f"/invitations/{invited['id']}/accept"))
    path = f"{seller.members}/{invited['id']}"
    done(seller.send("PUT", f"{path}/role", {"version": 2, "role": "rider"}))
    done(seller.send("POST", f"{path}/remove", {"version": 3}))
    owner, own = (person.session()["person"]["id"] for person in (seller, helper))
    assert entries(query, invited["id"]) == [
        ("member.invited", owner, "seller_staff", "invited"),
        ("member.invitation_accepted", own, "seller_staff", "active"),
        ("member.role_changed", owner, "rider", "active"),
        ("member.removed", owner, "rider", "removed"),
    ]
    declined = done(seller.send("POST", seller.members, {**body, "phone": service.new_number()}))
    refuser = service.sign_in(declined["phone"])
    done(refuser.send("POST", f"/invitations/{declined['id']}/decline"))
    own = refuser.session()["person"]["id"]
    assert ("member.invitation_declined", own, "seller_staff", "removed") in entries(
        query, declined["id"]
    )


def test_sign_outs_and_password_changes_are_recorded(service, member, query) -> None:
    person = member.session()["person"]["id"]
    done(service.sign_in(member.phone).send("POST", "/session/sign-out"))
    done(member.send("POST", "/session/sign-out-everywhere"))
    body = {"email": member.email, "new_password": "a different long one"}
    done(service.sign_in(member.phone).send("PUT", "/account/password-sign-in", body))
    actions = [action for action, actor, *_ in entries(query, person) if actor == person]
    for action in ("signed_out", "signed_out_everywhere", "credentials_changed"):
        assert f"user.{action}" in actions


def test_a_removed_owner_cannot_read_the_seller_by_repeating_the_registration(
    service, member, database
) -> None:
    key = uuid4().hex
    business = {"name": "Duka", "legal_type": "business", "phone": "0712345678"}
    first = done(member.send("POST", "/organisations", business, key=key))
    member.act_for(first["id"])
    heir = service.join(member, "seller_admin")
    (own,) = [
        item for item in done(heir.get(heir.members))["items"] if item["phone"] == member.phone
    ]
    done(heir.send("POST", f"{heir.members}/{own['id']}/remove", {"version": own["version"]}))
    repeat = member.send("POST", "/organisations", business, key=key)
    assert refusal(repeat) == (404, "not_found")
    assert first["code"] not in repeat.text


def test_repeating_a_sign_in_does_not_bring_back_an_ended_session(service, member) -> None:
    key = uuid4().hex
    done(service.try_password(member.email, GOOD_PASSWORD, key=key))
    done(member.send("POST", "/session/sign-out-everywhere"))
    repeat = service.try_password(member.email, GOOD_PASSWORD, key=key)
    assert refusal(repeat) == SIGN_IN_AGAIN


def test_a_token_replaced_while_it_is_first_used_is_refused(
    service, member, query, monkeypatch
) -> None:
    key, find = uuid4().hex, SessionAuthenticator._find
    first = done(service.try_password(member.email, GOOD_PASSWORD, key=key))["token"]
    replaced = []

    def overtaken(self, database, token_hash):
        found = find(self, database, token_hash)
        monkeypatch.setattr(SessionAuthenticator, "_find", find)
        again = service.try_password(member.email, GOOD_PASSWORD, key=key)
        replaced.append(done(again)["token"])
        return found

    monkeypatch.setattr(SessionAuthenticator, "_find", overtaken)
    used = "SELECT count(*) FROM session WHERE method = 'password' AND first_used_at IS NOT NULL"
    before = query(used)
    assert refusal(service.send("GET", "/session", token=first)) == (401, "unauthenticated")
    assert query(used) == before
    done(service.send("GET", "/session", token=replaced[0]))


def test_operator_staff_cannot_be_changed_through_a_sellers_path(service, admin) -> None:
    clerk = service.join(admin, "support")
    (held,) = [
        item for item in done(admin.get(admin.members))["items"] if item["phone"] == clerk.phone
    ]
    business = {"name": "Duka", "legal_type": "business", "phone": "0712345678"}
    seller_id = done(admin.send("POST", "/organisations", business))["id"]
    path = f"/organisations/{seller_id}/members/{held['id']}"
    change = {"version": held["version"], "reason": "A path that does not fit"}
    for answer in (
        admin.send("PUT", f"{path}/role", {**change, "role": "seller_staff"}),
        admin.send("POST", f"{path}/remove", change),
    ):
        assert refusal(answer) == (404, "not_found")
        assert answer.json()["error"]["message"] == "Member not found."
    assert "users.read" in clerk.session()["permissions"]


def test_a_sign_in_overtaken_by_a_password_change_opens_nothing(
    service, member, monkeypatch
) -> None:
    check, body = (
        PasswordCheck.check,
        {
            "email": member.email,
            "new_password": "a different long one",
            "current_password": GOOD_PASSWORD,
        },
    )

    def overtaken(self, email, password):
        proof = check(self, email, password)
        monkeypatch.setattr(PasswordCheck, "check", check)
        done(member.send("PUT", "/account/password-sign-in", body))
        return proof

    monkeypatch.setattr(PasswordCheck, "check", overtaken)
    late = service.try_password(member.email, GOOD_PASSWORD)
    assert refusal(late) == (401, "sign_in_failed")


def test_a_code_from_before_a_change_of_code_is_no_use_to_staff_or_others(service) -> None:
    old, new = service.code_for(ADMIN_PHONE), service.code_for(ADMIN_PHONE)
    if old != new:
        answer = service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=old)
        assert refusal(answer) == (401, "sign_in_failed")
    done(service.try_password(ADMIN_EMAIL, GOOD_PASSWORD, code=new))
