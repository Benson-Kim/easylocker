"""The rules the database keeps by itself, whatever the code does."""

from uuid import uuid4

import psycopg
import pytest


@pytest.fixture
def write(database):
    def run(statement: str, *values) -> None:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(statement, values)

    return run


@pytest.fixture
def person(write) -> str:
    person_id = str(uuid4())
    write(
        'INSERT INTO "user" (id, phone, full_name, status, failed_logins, version, created_at,'
        " updated_at) VALUES (%s, '+254712000001', 'A', 'active', 0, 1, now(), now())",
        person_id,
    )
    return person_id


@pytest.fixture
def shop(write) -> str:
    return organisation(write, "seller")


def organisation(write, kind: str) -> str:
    organisation_id = str(uuid4())
    write(
        "INSERT INTO organisation (id, kind, code, legal_type, name, country, phone, status,"
        " kyc_level, limits, version, created_at, updated_at) VALUES (%s, %s, %s, 'business',"
        " 'A', 'KE', '+254712000001', 'pending', 0, '{}', 1, now(), now())",
        organisation_id,
        kind,
        organisation_id[:8],
    )
    return organisation_id


def member(write, shop, person, role="seller_staff", kind="seller", status="active") -> None:
    write(
        "INSERT INTO organisation_member (id, organisation_id, organisation_kind, user_id, role_id,"
        " status, version, created_at, updated_at) VALUES (%s, %s, %s, %s,"
        " (SELECT id FROM role WHERE key = %s), %s, 1, now(), now())",
        str(uuid4()),
        shop,
        kind,
        person,
        role,
        status,
    )


def code(write, person, attempts=0, size=32) -> None:
    write(
        "INSERT INTO login_code (id, user_id, code_hmac, expires_at, attempts, created_at,"
        " updated_at) VALUES (%s, %s, %s, now(), %s, now(), now())",
        str(uuid4()),
        person,
        b"x" * size,
        attempts,
    )


def session(write, person, token=b"t" * 32) -> None:
    write(
        "INSERT INTO session (id, user_id, token_hash, method, expires_at, created_at, updated_at)"
        " VALUES (%s, %s, %s, 'code', now(), now(), now())",
        str(uuid4()),
        person,
        token,
    )


def test_a_person_holds_a_role_once_in_an_organisation(write, shop, person) -> None:
    member(write, shop, person)
    member(write, shop, person, role="seller_admin")
    with pytest.raises(psycopg.errors.UniqueViolation):
        member(write, shop, person, status="removed")


def test_a_role_stays_in_its_kind_of_organisation(write, shop, person) -> None:
    for kind in ("seller", "operator"):
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            member(write, shop, person, role="system_admin", kind=kind)


def test_an_invited_member_has_an_invitee(write, shop, person) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        member(write, shop, person, status="invited")


def test_a_person_has_one_live_code(write, person) -> None:
    code(write, person)
    with pytest.raises(psycopg.errors.UniqueViolation):
        code(write, person)
    write("UPDATE login_code SET consumed_at = now()")
    code(write, person)


@pytest.mark.parametrize("bad", [{"attempts": 6}, {"attempts": -1}, {"size": 6}])
def test_a_code_is_an_hmac_with_few_attempts(write, person, bad) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        code(write, person, **bad)


def test_a_token_is_stored_once_and_only_as_a_hash(write, person) -> None:
    session(write, person)
    with pytest.raises(psycopg.errors.UniqueViolation):
        session(write, person)
    with pytest.raises(psycopg.errors.CheckViolation):
        session(write, person, b"a readable token")


@pytest.mark.parametrize(
    "change",
    [
        "status = 'locked'",
        "locked_until = now()",
        "status = 'gone'",
        "phone = NULL",
        "phone = '0712000001'",
        "email = 'Upper@example.test'",
        "failed_logins = -1",
    ],
)
def test_an_account_stays_consistent(write, person, change) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        write(f'UPDATE "user" SET {change}')  # noqa: S608


def test_a_tax_number_is_unique_once_checked(write) -> None:
    claims = [organisation(write, "seller") for _ in range(2)]
    write("UPDATE organisation SET tax_id_ciphertext = 'x', tax_id_blind_index = 'same'")
    write("UPDATE organisation SET kyc_level = 1 WHERE id = %s", claims[0])
    with pytest.raises(psycopg.errors.UniqueViolation):
        write("UPDATE organisation SET kyc_level = 1 WHERE id = %s", claims[1])


def test_there_is_one_operator(write) -> None:
    organisation(write, "operator")
    organisation(write, "seller")
    organisation(write, "seller")
    with pytest.raises(psycopg.errors.UniqueViolation):
        organisation(write, "operator")


@pytest.mark.parametrize(
    "change",
    [
        "status = 'approved'",
        "kind = 'shop'",
        "legal_type = 'other'",
        "country = 'Kenya'",
        "kyc_level = -1",
        "tax_id_ciphertext = 'x'",
        "tax_id_blind_index = 'x'",
    ],
)
def test_an_organisation_stays_consistent(write, shop, change) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        write(f"UPDATE organisation SET {change}")  # noqa: S608
