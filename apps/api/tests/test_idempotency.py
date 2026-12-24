import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.callers import Caller, sample_app
from fastapi.testclient import TestClient

from app.shared.idempotency import RETENTION, WriteRequest, canonical_request, purge_expired
from app.shared.request_hash import RequestHasher

NOTE = {"title": "Once", "body": "only"}


def test_a_repeated_key_returns_the_first_response(caller, rows) -> None:
    key = uuid4().hex
    first = caller.send("POST", "/notes", NOTE, key=key)
    again = caller.send("POST", "/notes", {"body": "only", "title": "Once"}, key=key)

    assert (first.status_code, again.status_code) == (201, 201)
    assert first.json() == again.json()
    assert "Idempotency-Replayed" not in first.headers
    assert again.headers["Idempotency-Replayed"] == "true"
    assert (rows("note"), rows("audit_entry"), rows("outbox")) == (1, 1, 1)


def test_a_replay_wins_over_the_version_check(caller) -> None:
    path = f"/notes/{caller.write_note()['id']}"
    key = uuid4().hex
    change = {"version": 1, "title": "Changed"}

    first = caller.send("PATCH", path, change, key=key)
    again = caller.send("PATCH", path, change, key=key)

    assert first.json() == again.json()
    assert again.status_code == 200


def test_a_reused_key_with_a_different_body_is_refused(caller, rows) -> None:
    key = uuid4().hex
    caller.send("POST", "/notes", NOTE, key=key)
    refused = caller.send("POST", "/notes", {**NOTE, "title": "Other"}, key=key)

    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "idempotency_key_reused"
    assert rows("note") == 1


def test_a_reused_key_on_a_different_route_is_refused(caller) -> None:
    key = uuid4().hex
    first, second = caller.write_note(), caller.write_note()
    body = {"version": 1, "title": "Same body"}

    assert caller.send("PATCH", f"/notes/{first['id']}", body, key=key).status_code == 200
    assert caller.send("PATCH", f"/notes/{second['id']}", body, key=key).status_code == 422


def test_keys_of_different_callers_do_not_meet(caller, outsider, client) -> None:
    key = uuid4().hex
    colleague = Caller(client, caller.organisation_id)
    ids = {
        person.send("POST", "/notes", NOTE, key=key).json()["id"]
        for person in (caller, outsider, colleague)
    }

    assert len(ids) == 3


def test_a_failed_write_leaves_the_key_usable(caller, rows) -> None:
    path = f"/notes/{caller.write_note()['id']}"
    key = uuid4().hex
    body = {"version": 2, "title": "Early"}

    assert caller.send("PATCH", path, body, key=key).status_code == 409
    caller.send("PATCH", path, {"version": 1, "title": "Between"})
    assert caller.send("PATCH", path, body, key=key).status_code == 200
    assert rows("audit_entry") == 3


@pytest.mark.parametrize(
    "key", [None, "short", "x" * 129, "has spaces in the key", "quote'quote'quote"]
)
def test_a_write_without_a_proper_key_is_refused(client, caller, rows, key) -> None:
    headers = {**caller.headers, **({"Idempotency-Key": key} if key else {})}
    response = client.post("/notes", json=NOTE, headers=headers)

    assert response.status_code == 422
    assert rows("note") == 0


def test_parallel_requests_with_one_key_have_one_effect(caller, rows) -> None:
    key = uuid4().hex
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: caller.send("POST", "/notes", NOTE, key=key), range(8)))

    assert {response.status_code for response in responses} == {201}
    assert len({response.json()["id"] for response in responses}) == 1
    assert (rows("note"), rows("outbox")) == (1, 1)


def test_parallel_edits_have_one_winner(caller, rows) -> None:
    path = f"/notes/{caller.write_note()['id']}"
    with ThreadPoolExecutor(8) as pool:
        statuses = list(
            pool.map(
                lambda n: (
                    caller.send("PATCH", path, {"version": 1, "title": f"Edit {n}"}).status_code
                ),
                range(8),
            )
        )

    assert sorted(statuses) == [200] + [409] * 7
    assert caller.get(path).json()["version"] == 2
    assert rows("audit_entry") == 2


def test_an_expired_key_starts_afresh_and_is_purged(caller, clock, api, rows) -> None:
    key = uuid4().hex
    first = caller.send("POST", "/notes", NOTE, key=key).json()
    clock.advance(RETENTION + timedelta(seconds=1))
    second = caller.send("POST", "/notes", {**NOTE, "title": "Later"}, key=key)

    assert second.status_code == 201
    assert second.json()["id"] != first["id"]
    clock.advance(RETENTION + timedelta(seconds=1))
    with api.state.kernel.transactions.sessions.begin() as session:
        assert purge_expired(session, clock.now()) == 1
    assert rows("idempotency_record") == 0


def test_the_request_hash_needs_the_server_key(caller, query) -> None:
    body = {"title": "Sealed", "body": "inside", "passphrase": "482913"}
    key = uuid4().hex
    caller.send("POST", "/notes", body, key=key)

    ((stored, version),) = query(
        "SELECT request_hash, request_hash_key_version FROM idempotency_record"
    )
    scope = f"person:{caller.organisation_id}:{caller.headers['X-Stub-User']}"
    content = canonical_request("POST", "/notes", "", body)
    unkeyed = [content, b"\0".join([scope.encode(), key.encode(), content])]
    assert stored not in [hashlib.sha256(message).digest() for message in unkeyed]
    signed = [
        WriteRequest(key, scope, content, RequestHasher.parse(f"1:{letter * 32}")).current_hash()
        for letter in "tu"
    ]
    assert (stored, version) == (signed[0], 1)
    assert signed[0] != signed[1]


def test_a_repeat_is_recognised_across_a_key_rotation(database, clock, rows) -> None:
    old, new = f"1:{'a' * 32}", f"2:{'b' * 32}"
    key, headers = uuid4().hex, None
    replies = []
    for keys in (old, f"{new},{old}", new):
        with TestClient(sample_app(database, clock, request_hash_keys=keys)) as client:
            caller = Caller(client)
            headers = headers or caller.headers
            caller.headers = headers
            replies.append(caller.send("POST", "/notes", {"title": "a", "body": "b"}, key=key))

    first, rotated, retired = replies
    assert first.json() == rotated.json()
    assert rotated.headers["Idempotency-Replayed"] == "true"
    assert (retired.status_code, retired.json()["error"]["code"]) == (409, "response_not_kept")
    assert rows("note") == 1
