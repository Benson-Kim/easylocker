import asyncio
import json

import pytest
from devdb.callers import sample_app, settings_for
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from app.main import create_app
from app.shared.http.dependencies import CurrentKernel
from app.shared.http.middleware import MAX_BODY_BYTES, BodyLimit
from app.shared.reference import reference_for
from app.shared.settings import MigrationSettings, Settings

NAME = "Wanjiku Kamau"


def log_lines(output: str) -> list[dict]:
    return [json.loads(line) for line in output.splitlines()]


def test_oversize_body_is_refused_before_reading() -> None:
    sent = []

    async def never_called(scope, receive, send) -> None:
        raise AssertionError("the application was reached")

    async def receive():
        raise AssertionError("the body was read")

    async def send(message) -> None:
        sent.append(message)

    declared = str(MAX_BODY_BYTES + 1).encode()
    scope = {"type": "http", "method": "POST", "headers": [(b"content-length", declared)]}
    asyncio.run(BodyLimit(never_called)(scope, receive, send))

    assert sent[0]["status"] == 413


@pytest.mark.parametrize("signed_in", [True, False])
def test_an_undeclared_oversize_body_stops_at_the_limit(client, caller, rows, signed_in) -> None:
    produced = 0

    def endless():
        nonlocal produced
        for _ in range(400):
            produced += 1
            yield b"x" * 16_384

    headers = {**(caller.headers if signed_in else {}), "Idempotency-Key": "k" * 16}
    headers["Content-Type"] = "application/json"
    response = client.post("/notes", content=endless(), headers=headers)

    assert (response.status_code, response.json()["error"]["code"]) == (413, "request_too_large")
    assert response.json()["error"]["reference"] == reference_for(response.headers["X-Request-Id"])
    assert rows("note") == 0


def test_a_body_at_the_limit_is_read(client, caller) -> None:
    padding = b" " * (MAX_BODY_BYTES - 26)
    body = b'{"title": "a", "body": ""}' + padding
    headers = {**caller.headers, "Idempotency-Key": "k" * 16, "Content-Type": "application/json"}

    assert len(body) == MAX_BODY_BYTES
    assert client.post("/notes", content=body, headers=headers).status_code == 201


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_disabled_in_production(database, path: str) -> None:
    settings = settings_for(database, environment="production", stub_actor_enabled=False)
    with TestClient(create_app(settings)) as client:
        assert client.get(path).status_code == 404


def test_docs_are_served_in_development(client) -> None:
    assert client.get("/docs").status_code == 200
    assert "/notes" in client.get("/openapi.json").json()["paths"]


KEYS = f"1:{'k' * 32}"


def environment(**values: str) -> dict[str, str]:
    return {
        "database_url": "postgresql://u:p@h/d",
        "redis_url": "redis://h",
        "request_hash_keys": KEYS,
        **values,
    }


@pytest.fixture
def _bare_environment(monkeypatch) -> None:
    for name in (
        "ENVIRONMENT",
        "STUB_ACTOR_ENABLED",
        "DATABASE_URL",
        "REDIS_URL",
        "REQUEST_HASH_KEYS",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.usefixtures("_bare_environment")
def test_settings_refuse_stub_without_explicit_environment() -> None:
    with pytest.raises(ValidationError, match="environment"):
        Settings(_env_file=None, stub_actor_enabled=True, **environment())
    with pytest.raises(ValidationError, match="environment"):
        Settings(_env_file=None, **environment())


@pytest.mark.usefixtures("_bare_environment")
@pytest.mark.parametrize("name", ["", "Local", "prod", "dev"])
def test_an_unknown_environment_is_refused(name: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **environment(environment=name))


@pytest.mark.usefixtures("_bare_environment")
@pytest.mark.parametrize("name", ["ci", "staging", "production"])
def test_the_stub_is_refused_outside_development(name: str) -> None:
    assert Settings(_env_file=None, **environment(environment=name)).environment == name
    with pytest.raises(ValidationError, match="STUB_ACTOR_ENABLED"):
        Settings(_env_file=None, stub_actor_enabled=True, **environment(environment=name))


def test_settings_repr_has_no_password() -> None:
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url="postgresql://u:hunter2@h/d",
        redis_url="redis://u:hunter2@h",
        request_hash_keys=f"1:{'hunter2' * 5}",
    )
    migration = MigrationSettings(
        _env_file=None, migration_database_url="postgresql://u:hunter2@h/d"
    )

    assert "hunter2" not in f"{settings!r} {settings} {migration!r}"


def test_a_warning_is_logged_when_the_stub_is_on(capsys, database) -> None:
    for enabled in (True, False):
        with TestClient(sample_app(database, stub_actor_enabled=enabled)):
            pass
        events = [line["event"] for line in log_lines(capsys.readouterr().out)]
        assert ("app.stub_actor_enabled" in events) is enabled


FEED = (
    "INSERT INTO note_feed (id, message_id, note_id, topic, version, created_at) VALUES"
    " (gen_random_uuid(), '3f2504e0-4f89-41d3-9a0c-0305e82c3301', gen_random_uuid(),"
    " '{topic}', 1, now())"
)
INSERT = (
    "INSERT INTO note (id, organisation_id, title, body, status, wrong_guesses, version,"
    " created_at, updated_at) VALUES"
    " (gen_random_uuid(), gen_random_uuid(), '{title}', 'Moi Avenue flat B', {status}, 0, 1,"
    " now(), now())"
)


@pytest.fixture
def broken(database):
    router = APIRouter()

    def run(kernel, *statements: str) -> None:
        def execute(session) -> None:
            for statement in statements:
                session.execute(text(statement))

        kernel.read(execute)

    @router.get("/missing")
    def missing(kernel: CurrentKernel) -> None:
        run(kernel, INSERT.format(title=NAME, status="NULL"))

    @router.get("/check")
    def check(kernel: CurrentKernel) -> None:
        run(kernel, INSERT.format(title=NAME, status="'nonsense'"))

    @router.get("/duplicate")
    def duplicate(kernel: CurrentKernel) -> None:
        run(kernel, FEED.format(topic=NAME), FEED.format(topic=NAME))

    return create_app(settings_for(database), routers=[router])


@pytest.mark.parametrize("path", ["/missing", "/check"])
def test_a_programming_error_is_a_500_and_logs_no_row_values(broken, capsys, path: str) -> None:
    with TestClient(broken) as client:
        response = client.get(path)

    assert response.status_code == 500
    output = capsys.readouterr().out
    assert NAME not in output
    assert "Moi Avenue" not in output
    (crashed,) = (line for line in log_lines(output) if line["event"] == "request.crashed")
    assert "table=note" in crashed["exception"]
    assert "sqlstate=23" in crashed["exception"]


def test_a_duplicate_is_a_conflict_and_names_the_constraint(broken, capsys) -> None:
    with TestClient(broken) as client:
        response = client.get("/duplicate")

    assert response.status_code == 409
    output = capsys.readouterr().out
    assert NAME not in output
    (refused,) = (line for line in log_lines(output) if "constraint_refused" in line["event"])
    assert (refused["sqlstate"], refused["constraint"], refused["table"]) == (
        "23505",
        "uq_note_feed_message_id",
        "note_feed",
    )


@pytest.mark.parametrize(
    "keys",
    [
        "",
        "k" * 40,
        "1:short",
        f"0:{'k' * 32}",
        f"1:{'k' * 32},1:{'j' * 32}",
        f"1:CHANGE_ME{'k' * 32}",
    ],
)
def test_an_unusable_hash_key_stops_the_start(keys: str) -> None:
    with pytest.raises(ValidationError, match="request_hash_keys"):
        Settings(_env_file=None, **environment(environment="test", request_hash_keys=keys))


@pytest.mark.usefixtures("_bare_environment")
def test_the_hash_key_is_required() -> None:
    given = environment(environment="test")
    del given["request_hash_keys"]
    with pytest.raises(ValidationError, match="request_hash_keys"):
        Settings(_env_file=None, **given)
