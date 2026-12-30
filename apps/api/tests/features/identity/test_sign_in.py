from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from argon2 import PasswordHasher
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, done, refusal
from sqlalchemy import event

REFUSED = (401, "sign_in_failed")
UNKNOWN_EMAIL, UNKNOWN_PHONE = "nobody@example.test", "+254712999999"


def shown(response):
    """An answer without the parts that differ for every request."""
    body = response.json()
    body["error"].pop("reference")
    dropped = {"x-request-id", "date"}
    kept = {name: value for name, value in response.headers.items() if name not in dropped}
    return response.status_code, body, kept


def statements_of(service, attempt):
    seen = []

    def note(connection, cursor, statement, *_):
        seen.append(statement)

    event.listen(service.kernel.engine, "before_cursor_execute", note)
    try:
        answer = attempt()
    finally:
        event.remove(service.kernel.engine, "before_cursor_execute", note)
    return answer, seen


def test_a_password_opens_a_session(service, member) -> None:
    signed_in = done(service.try_password(f"  {member.email.upper()} ", GOOD_PASSWORD))
    session = done(service.send("GET", "/session", token=signed_in["token"]))
    assert session["person"]["email"] == member.email
    assert session["person"]["has_password"] is True


def test_an_unknown_account_and_a_wrong_password_look_the_same(service, member) -> None:
    hashed = []
    verify = PasswordHasher.verify

    def counted(self, stored, given):
        hashed.append(stored)
        return verify(self, stored, given)

    with patch.object(PasswordHasher, "verify", counted):
        wrong, wrong_steps = statements_of(
            service, lambda: service.try_password(member.email, "not the password")
        )
        unknown, unknown_steps = statements_of(
            service, lambda: service.try_password(UNKNOWN_EMAIL, "not the password")
        )
    assert refusal(wrong) == REFUSED
    assert shown(wrong) == shown(unknown)
    assert wrong_steps == unknown_steps
    assert len(hashed) == 2
    settings = {stored.rsplit("$", 2)[0] for stored in hashed}
    assert len(settings) == 1, "both take the same work"


def test_an_unknown_number_and_a_wrong_code_look_the_same(service, member) -> None:
    code = service.code_for(member.phone)
    wrong_code = f"{(int(code) + 1) % 1_000_000:06d}"
    wrong, wrong_steps = statements_of(service, lambda: service.try_code(member.phone, wrong_code))
    unknown, unknown_steps = statements_of(
        service, lambda: service.try_code(UNKNOWN_PHONE, wrong_code)
    )
    assert refusal(wrong) == REFUSED
    assert shown(wrong) == shown(unknown)
    assert wrong_steps == unknown_steps


def test_asking_for_a_code_says_nothing_about_the_number(service) -> None:
    known, known_steps = statements_of(service, lambda: service.request_code(ADMIN_PHONE))
    unknown, unknown_steps = statements_of(service, lambda: service.request_code(UNKNOWN_PHONE))
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert known_steps == unknown_steps
    assert service.deliver_codes() == 2
    assert [sent.phone.reveal() for sent in service.phone.sent] == [ADMIN_PHONE]


def test_no_password_opens_an_account_that_has_none(service, admin) -> None:
    phone = service.new_number()
    invited = {"full_name": "New", "phone": phone, "role": "support"}
    done(admin.send("POST", admin.members, invited))
    assert service.sign_in(phone).session()["person"]["has_password"] is False
    for guess in ("None", "x", GOOD_PASSWORD):
        assert refusal(service.try_password(UNKNOWN_EMAIL, guess)) == REFUSED


def test_a_disabled_account_can_neither_sign_in_nor_stay_signed_in(
    service, admin, database
) -> None:
    code = service.code_for(ADMIN_PHONE)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE \"user\" SET status = 'disabled'")
    assert refusal(service.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == REFUSED
    assert refusal(service.try_code(ADMIN_PHONE, code)) == REFUSED
    assert refusal(admin.get("/session")) == (401, "unauthenticated")


def test_a_code_works_once(service, member) -> None:
    code = service.code_for(member.phone)
    done(service.try_code(member.phone, code))
    assert refusal(service.try_code(member.phone, code)) == REFUSED


def test_a_code_expires(service, member) -> None:
    code = service.code_for(member.phone)
    service.clock.advance(timedelta(minutes=10))
    assert refusal(service.try_code(member.phone, code)) == REFUSED


def test_a_code_works_until_just_before_it_expires(service, member) -> None:
    code = service.code_for(member.phone)
    service.clock.advance(timedelta(minutes=9, seconds=59))
    done(service.try_code(member.phone, code))


def test_a_code_stops_working_after_five_wrong_tries(service, member, query) -> None:
    code = service.code_for(member.phone)
    wrong = f"{(int(code) + 1) % 1_000_000:06d}"
    for _ in range(5):
        assert refusal(service.try_code(member.phone, wrong)) == REFUSED
    assert refusal(service.try_code(member.phone, code)) == REFUSED
    assert query("SELECT attempts FROM login_code WHERE consumed_at IS NULL") == [(5,)]


def test_a_new_code_replaces_the_earlier_one(service, member, query) -> None:
    first = service.code_for(member.phone)
    second = service.code_for(member.phone)
    assert query("SELECT count(*) FROM login_code WHERE consumed_at IS NULL") == [(1,)]
    if first != second:
        assert refusal(service.try_code(member.phone, first)) == REFUSED
    done(service.try_code(member.phone, second))


def test_a_code_is_for_one_person(service, admin, member) -> None:
    other = service.join(admin, "support")
    code = service.code_for(member.phone)
    assert refusal(service.try_code(other.phone, code)) == REFUSED
    done(service.try_code(member.phone, code))


@pytest.mark.parametrize("way", ["password", "code"])
def test_a_repeated_sign_in_replaces_a_token_that_never_arrived(
    service, member, query, way
) -> None:
    key = uuid4().hex
    if way == "password":

        def attempt():
            return service.try_password(member.email, GOOD_PASSWORD, key=key)

    else:
        code = service.code_for(member.phone)

        def attempt():
            return service.try_code(member.phone, code, key=key)

    lost, repeat = attempt(), attempt()
    assert repeat.headers["Idempotency-Replayed"] == "true"
    first, second = done(lost), done(repeat)
    assert first["sign_in_id"] == second["sign_in_id"]
    assert first["token"] != second["token"]
    assert service.send("GET", "/session", token=first["token"]).status_code == 401
    done(service.send("GET", "/session", token=second["token"]))
    assert query(f"SELECT count(*) FROM session WHERE id = '{first['sign_in_id']}'") == [(1,)]  # noqa: S608


def test_a_repeated_sign_in_never_replaces_a_token_in_use(service, member) -> None:
    key = uuid4().hex
    first = done(service.try_password(member.email, GOOD_PASSWORD, key=key))
    done(service.send("GET", "/session", token=first["token"]))
    repeat = service.try_password(member.email, GOOD_PASSWORD, key=key)
    assert refusal(repeat) == (409, "sign_in_again")
    done(service.send("GET", "/session", token=first["token"]))


def test_a_late_repeat_gets_no_token(service, member) -> None:
    key = uuid4().hex
    done(service.try_password(member.email, GOOD_PASSWORD, key=key))
    service.clock.advance(timedelta(minutes=10))
    repeat = service.try_password(member.email, GOOD_PASSWORD, key=key)
    assert refusal(repeat) == (409, "sign_in_again")


def test_the_key_of_a_sign_in_is_no_use_without_the_password(service, member) -> None:
    key = uuid4().hex
    done(service.try_password(member.email, GOOD_PASSWORD, key=key))
    stolen = service.try_password(member.email, "wrong", key=key)
    assert stolen.status_code in {409, 422}
    assert "token" not in stolen.json()


def test_nothing_that_was_typed_is_stored_readably(service, member, query) -> None:
    code = service.code_for(member.phone)
    token = done(service.try_code(member.phone, code))["token"]
    done(service.try_password(member.email, GOOD_PASSWORD))
    for table in ("session", "login_code", "outbox", "audit_entry", "idempotency_record", '"user"'):
        stored = str(query(f"SELECT row_to_json(t)::text FROM {table} t"))  # noqa: S608
        for secret in (token, GOOD_PASSWORD, f'"{code}"'):
            assert secret not in stored, table


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/sign-in/password", {"email": ADMIN_EMAIL, "password": "x", "status": "active"}),
        ("/sign-in/password", {"email": "not an address", "password": "x"}),
        ("/sign-in/code", {"phone": ADMIN_PHONE, "code": "123456", "user_id": "1"}),
        ("/sign-in/code", {"phone": "12", "code": "123456"}),
        ("/sign-in/code-requests", {"phone": "+254 not a number"}),
    ],
)
def test_malformed_sign_ins_are_refused(service, path, body) -> None:
    assert service.send("POST", path, body).status_code == 422
