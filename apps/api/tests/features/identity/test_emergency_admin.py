"""The way in when nobody is left who can ask for a colleague or agree to one."""

import pytest
from devdb.callers import TEST_KEYS
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, done, refusal
from pydantic import ValidationError

from app.emergency_admin import main
from app.features.identity.domain.notices import Notice
from app.shared.settings import get_settings

WHY = "The only administrator lost their phone, the owner asked for this"
NEW = ["help@example.test", "Second Start", "0712 000 009", WHY]
NEW_PHONE = "+254712000009"
ANOTHER_PASSWORD = "another good long one"  # noqa: S105


@pytest.fixture(autouse=True)
def deployment(monkeypatch, database):
    values = {
        "DATABASE_URL": database.app_url,
        "REDIS_URL": "redis://localhost:1/0",
        "ENVIRONMENT": "test",
        "EMERGENCY_ADMIN_PASSWORD": ANOTHER_PASSWORD,
        **{name.upper(): key for name, key in TEST_KEYS.items()},
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    yield monkeypatch
    get_settings.cache_clear()


def register(query):
    return query("SELECT status, role, reason, requested_by FROM staff_request ORDER BY created_at")


def test_it_makes_an_administrator_and_leaves_a_mark(service, admin, query, capsys) -> None:
    second = service.join(admin, "operations")

    assert main(NEW) == 0

    printed = capsys.readouterr()
    assert ANOTHER_PASSWORD not in printed.out + printed.err
    made = service.sign_in_staff(NEW[0], NEW_PHONE, ANOTHER_PASSWORD)
    [operator] = made.session()["organisations"]
    assert operator["roles"] == ["system_admin"]
    marks = [row for row in register(query) if row[0] == "emergency"]
    assert marks == [("emergency", "system_admin", WHY, None)]
    [notice] = [
        item
        for item in done(second.get("/staff-notices?seen=false"))["items"]
        if item["kind"] == "emergency_admin"
    ]
    assert notice["person_name"] == "Second Start"
    about_me = done(made.get("/staff-notices"))["items"]
    assert notice["id"] not in {item["id"] for item in about_me}
    refused = made.send("POST", f"/staff-notices/{notice['id']}/seen", {"version": 1})
    assert refusal(refused) == (403, "about_yourself")
    done(second.send("POST", f"/staff-notices/{notice['id']}/seen", {"version": 1}))
    [seen] = done(second.get("/staff-requests?status=emergency"))["items"]
    assert (seen["reason"], seen["requested_by_name"]) == (WHY, None)
    audited = query("SELECT actor_kind FROM audit_entry WHERE action = 'staff.emergency_admin'")
    assert audited == [("system",)]


def test_every_other_person_who_can_approve_is_told(service, admin) -> None:
    second, support = service.join(admin, "operations"), service.join(admin, "support")
    assert main(NEW) == 0
    service.deliver_codes()
    told = [phone for phone, notice in service.phone.notices if notice is Notice.EMERGENCY_ADMIN]
    assert sorted(told) == sorted([admin.phone, second.phone])
    assert support.phone not in told


def test_somebody_who_was_locked_out_gets_back_in(service, admin, query) -> None:
    arguments = [ADMIN_EMAIL, "Root Admin", ADMIN_PHONE, WHY]
    assert main(arguments) == 0
    assert refusal(admin.get("/session")) == (401, "unauthenticated")
    assert refusal(service.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == (401, "sign_in_failed")
    service.sign_in_staff(ADMIN_EMAIL, ADMIN_PHONE, ANOTHER_PASSWORD)
    assert len(query("SELECT id FROM organisation_member")) == 1


def test_a_removed_administrator_is_taken_back(service, admin, query) -> None:
    other = service.join(admin, "system_admin")
    listed = done(other.get(other.members))["items"]
    held = next(item for item in listed if item["phone"] == admin.phone)
    path = f"{other.members}/{held['id']}/remove"
    done(other.send("POST", path, {"version": held["version"]}))
    assert main([ADMIN_EMAIL, "Root Admin", ADMIN_PHONE, WHY]) == 0
    back = service.sign_in_staff(ADMIN_EMAIL, ADMIN_PHONE, ANOTHER_PASSWORD)
    assert back.session()["organisations"][0]["roles"] == ["system_admin"]


def test_whom_a_role_does_not_fit_is_still_refused(service, admin, seller, query, capsys) -> None:
    clerk = service.join(admin, "operations")
    before = query("SELECT count(*) FROM organisation_member WHERE status = 'active'")
    for phone, told in ((seller.phone, "Mama Mboga"), (clerk.phone, "operations")):
        assert main(["x@example.test", "Somebody", phone, WHY]) == 1
        assert told in capsys.readouterr().err
    assert query("SELECT count(*) FROM organisation_member WHERE status = 'active'") == before
    assert clerk.get("/session").status_code == 200


def test_what_changes_nothing(service, admin, query, deployment, capsys) -> None:
    before = register(query)
    assert main([*NEW[:3], "because"]) == 1
    assert main([ADMIN_EMAIL, *NEW[1:]]) == 1
    deployment.setenv("EMERGENCY_ADMIN_PASSWORD", "tooshort")
    assert main(NEW) == 1
    assert "tooshort" not in capsys.readouterr().err
    assert register(query) == before
    assert query(f"""SELECT count(*) FROM "user" WHERE phone = '{NEW_PHONE}'""") == [(0,)]  # noqa: S608
    deployment.delenv("EMERGENCY_ADMIN_PASSWORD")
    with pytest.raises(ValidationError, match="emergency_admin_password"):
        main(NEW)


def test_an_empty_system_starts_the_ordinary_way(empty_of_people, query, capsys) -> None:
    assert main(NEW) == 1
    assert "first administrator" in capsys.readouterr().err
    assert query('SELECT count(*) FROM "user"') == [(0,)]


@pytest.fixture
def empty_of_people(database):
    return database
