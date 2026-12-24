import json
import re

import pytest
from devdb import schema
from devdb.callers import Caller, sample_app, settings_for
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import create_app
from app.shared.http.reads import is_read_entry
from app.shared.http.views import ReadView
from app.shared.http.writes import is_write_entry
from app.shared.reference import ALPHABET, reference_for

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def log_lines(output: str) -> list[dict]:
    return [json.loads(line) for line in output.splitlines()]


def test_every_response_has_an_id_and_errors_quote_it(client: TestClient) -> None:
    refused = client.get("/nowhere")

    assert refused.status_code == 404
    reference = refused.json()["error"]["reference"]
    assert re.fullmatch(f"[{ALPHABET}]{{4}} [{ALPHABET}]{{4}}", reference)
    assert reference == reference_for(refused.headers["X-Request-Id"])
    assert refused.headers["X-Content-Type-Options"] == "nosniff"
    assert client.get("/health/live").headers["X-Request-Id"] != refused.headers["X-Request-Id"]


def test_error_reference_is_server_generated(capsys, database) -> None:
    supplied = "victim-request-id-abc"
    with TestClient(sample_app(database)) as client:
        first, second = (
            client.get("/nowhere", headers={"X-Request-Id": supplied}) for _ in range(2)
        )

    references = {response.json()["error"]["reference"] for response in (first, second)}
    assert len(references) == 2
    assert supplied not in references
    finished = [
        line for line in log_lines(capsys.readouterr().out) if line["event"] == "request.finished"
    ]
    assert [line["client_request_id"] for line in finished] == [supplied, supplied]
    assert {line["reference"] for line in finished} == references


@pytest.mark.parametrize("supplied", ["short", "x" * 65, 'bad"value-here'])
def test_a_malformed_client_request_id_is_not_logged(capsys, database, supplied: str) -> None:
    with TestClient(sample_app(database)) as client:
        client.get("/health/live", headers={"X-Request-Id": supplied})

    (finished,) = (
        line for line in log_lines(capsys.readouterr().out) if line["event"] == "request.finished"
    )
    assert finished["client_request_id"] is None


def test_a_crash_answers_with_a_reference_and_no_detail(capsys, database) -> None:
    app = sample_app(database)

    @app.get("/crash")
    def crash() -> None:
        raise RuntimeError("handover code 483920 leaked")

    with TestClient(app) as client:
        response = client.get("/crash")

    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "internal_error"
    assert "RuntimeError" not in response.text
    output = capsys.readouterr().out
    crashed = next(line for line in log_lines(output) if line["event"] == "request.crashed")
    assert crashed["reference"] == error["reference"]
    assert "RuntimeError" in crashed["exception"]
    assert "483920" not in output


def test_a_planted_code_is_redacted_from_logs(capsys, database) -> None:
    planted = ["483920", "0712345678", "A123456789Z"]
    with TestClient(sample_app(database)) as client:
        caller = Caller(client)
        caller.write_note(title=f"Code {planted[0]}", body=" ".join(planted))
        caller.get("/notes", params={"cursor": planted[0]})
        caller.get(f"/notes/{planted[1]}")
        caller.send("POST", "/notes", {"title": "\x00", "body": " ".join(planted)})
        caller.send("POST", "/notes", {planted[2]: planted[0]})

    output = capsys.readouterr().out
    assert len([line for line in log_lines(output) if line["event"] == "request.finished"]) == 5
    assert "database.value_refused" in output
    for secret in planted:
        assert secret not in output


def test_validation_errors_do_not_echo_what_was_sent(caller) -> None:
    response = caller.send("POST", "/notes", {"title": ["483920"], "body": 5})

    assert response.status_code == 422
    assert "483920" not in response.text


def test_the_log_names_the_route_not_the_address(capsys, database) -> None:
    with TestClient(sample_app(database)) as client:
        note = Caller(client).write_note()
        Caller(client).get(f"/notes/{note['id']}")

    finished = [
        line for line in log_lines(capsys.readouterr().out) if line["event"] == "request.finished"
    ]
    assert [line["route"] for line in finished] == ["/notes", "/notes/{note_id}"]
    assert finished[0]["status_code"] == 201
    assert finished[0]["method"] == "POST"


def test_requests_without_an_actor_are_refused(client: TestClient) -> None:
    assert client.get("/notes").status_code == 401


def test_the_stub_actor_is_off_by_default(database) -> None:
    with TestClient(sample_app(database, stub_actor_enabled=False)) as client:
        assert Caller(client).get("/notes").status_code == 401


def test_the_stub_actor_cannot_be_enabled_in_production(database) -> None:
    with pytest.raises(ValidationError, match="STUB_ACTOR_ENABLED"):
        settings_for(database, environment="production")


def test_a_missing_setting_is_named_and_no_value_is_shown(monkeypatch) -> None:
    from app.shared.settings import Settings

    for name in ("DATABASE_URL", "REDIS_URL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValidationError) as failure:
        Settings(_env_file=None, database_url="nonsense-secret-value")

    assert "redis_url" in str(failure.value)
    assert "nonsense-secret-value" not in str(failure.value)


def read_routes(app: FastAPI) -> list[tuple[APIRoute, set[object]]]:
    return [(route, calls) for route, calls in api_routes(app) if "GET" in route.methods]


def api_routes(app: FastAPI) -> list[tuple[APIRoute, set[object]]]:
    found = []

    def collect(dependant) -> set[object]:
        calls = {dependant.call}
        for child in dependant.dependencies:
            calls |= collect(child)
        return calls

    def walk(routes) -> None:
        for route in routes:
            if isinstance(route, APIRoute):
                found.append((route, collect(route.dependant)))
            elif hasattr(route, "original_router"):
                walk(route.original_router.routes)
            elif hasattr(route, "routes"):
                walk(route.routes)

    walk(app.routes)
    return found


def test_every_write_route_has_exactly_one_write_entry(api: FastAPI) -> None:
    writing = [item for item in api_routes(api) if item[0].methods & WRITE_METHODS]

    assert len(writing) >= 7
    for route, calls in writing:
        assert len([call for call in calls if is_write_entry(call)]) == 1, route.path


def test_every_read_route_says_when_its_data_was_read(api: FastAPI) -> None:
    reading = [
        (route, calls) for route, calls in read_routes(api) if not route.path.startswith("/health/")
    ]

    assert len(reading) >= 2
    for route, calls in reading:
        assert issubclass(route.response_model, ReadView), route.path
        assert len([call for call in calls if is_read_entry(call)]) == 1, route.path


def test_ready_when_the_schema_is_current(client: TestClient) -> None:
    assert client.get("/health/ready").json() == {"status": "ok"}


def test_not_ready_while_the_schema_is_behind(empty_database) -> None:
    with TestClient(create_app(settings_for(empty_database))) as client:
        assert client.get("/health/ready").status_code == 503
        schema.upgrade(empty_database.owner_url, "0001")
        behind = client.get("/health/ready")
        assert (behind.status_code, behind.json()) == (503, {"status": "not_ready"})
        schema.upgrade(empty_database.owner_url)
        assert client.get("/health/ready").status_code == 200


def test_ready_when_the_schema_is_ahead_of_this_release(fresh_database) -> None:
    with fresh_database.cluster.connect_admin(fresh_database.name) as connection:
        connection.execute("UPDATE alembic_version SET version_num = '9000'")

    with TestClient(sample_app(fresh_database)) as client:
        assert client.get("/health/ready").status_code == 200


def test_database_loss_is_a_clean_failure_and_live_stays_up(fresh_sample_database) -> None:
    with TestClient(sample_app(fresh_sample_database)) as client:
        caller = Caller(client)
        caller.write_note()
        fresh_sample_database.cluster.drop_database(fresh_sample_database.name)

        ready = client.get("/health/ready")
        assert (ready.status_code, ready.json()) == (503, {"status": "not_ready"})
        assert client.get("/health/live").status_code == 200
        refused = caller.get("/notes")
        assert (refused.status_code, refused.json()["error"]["code"]) == (503, "unavailable")
        assert refused.headers["Retry-After"]


def test_a_connection_lost_between_requests_is_replaced(client, caller, database) -> None:
    caller.write_note()
    with database.cluster.connect_admin() as connection:
        connection.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (database.name,),
        )

    assert caller.get("/notes").status_code == 200


@pytest.mark.parametrize(
    ("content_type", "body"),
    [
        ("text/plain", b"not json"),
        ("application/json", b"{broken"),
        ("application/json", b"\xff\xfe"),
        ("application/json", b""),
        ("application/json", b"[" * 100_000),
        ("application/json", b'{"title": "\\ud800", "body": ""}'),
        ("application/json", b'{"title": NaN, "body": ""}'),
        ("application/x-www-form-urlencoded", b"title=a&body=b"),
    ],
)
def test_a_malformed_body_is_refused_without_a_crash(
    client: TestClient, caller, rows, content_type: str, body: bytes
) -> None:
    headers = {**caller.headers, "Idempotency-Key": "k" * 16, "Content-Type": content_type}
    response = client.post("/notes", content=body, headers=headers)

    assert response.status_code in {400, 415, 422}
    assert response.json()["error"]["reference"]
    assert rows("note") == 0


def test_the_documented_error_shape_is_the_real_one(api: FastAPI) -> None:
    document = api.openapi()
    assert "HTTPValidationError" not in document["components"]["schemas"]
    for path in document["paths"].values():
        for operation in path.values():
            shape = operation["responses"]["422"]["content"]["application/json"]["schema"]
            assert shape == {"$ref": "#/components/schemas/ErrorBody"}
