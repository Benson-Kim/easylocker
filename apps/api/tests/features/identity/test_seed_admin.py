import pytest
from devdb.callers import TEST_KEYS
from devdb.identity import GOOD_PASSWORD
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import create_app
from app.seed_admin import main
from app.shared.settings import get_settings

ARGUMENTS = ["first@example.test", "First Admin", "0712 000 009"]


@pytest.fixture
def deployment(monkeypatch, database):
    values = {
        "DATABASE_URL": database.app_url,
        "REDIS_URL": "redis://localhost:1/0",
        "ENVIRONMENT": "test",
        "FIRST_ADMIN_PASSWORD": GOOD_PASSWORD,
        **{name.upper(): key for name, key in TEST_KEYS.items()},
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    yield monkeypatch
    get_settings.cache_clear()


def test_the_first_administrator_is_made_once(deployment, query, capsys) -> None:
    assert main(ARGUMENTS) == 0
    assert main(["second@example.test", "Second", "0712 000 010"]) == 1
    printed = capsys.readouterr()
    assert GOOD_PASSWORD not in printed.out + printed.err
    assert "already exists" in printed.err
    assert query('SELECT email FROM "user"') == [("first@example.test",)]
    assert query("SELECT kind, status FROM organisation") == [("operator", "active")]

    with TestClient(create_app(get_settings())) as client:
        signed_in = client.post(
            "/sign-in/password",
            json={"email": "first@example.test", "password": GOOD_PASSWORD},
            headers={"Idempotency-Key": "k" * 16},
        ).json()
        headers = {"Authorization": f"Bearer {signed_in['token']}"}
        session = client.get("/session", headers=headers).json()
    assert session["organisations"][0]["roles"] == ["system_admin"]


def test_a_weak_first_password_changes_nothing(deployment, query, capsys) -> None:
    deployment.setenv("FIRST_ADMIN_PASSWORD", "tooshort")
    assert main(ARGUMENTS) == 1
    assert "tooshort" not in capsys.readouterr().err
    assert query('SELECT count(*) FROM "user"') == [(0,)]


def test_the_password_comes_from_the_environment(deployment, tmp_path) -> None:
    deployment.delenv("FIRST_ADMIN_PASSWORD")
    with pytest.raises(ValidationError, match="first_admin_password"):
        main(ARGUMENTS)
