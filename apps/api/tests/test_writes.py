from uuid import uuid4

import pytest
from devdb.sample.commands import ArchiveNote, WriteNote
from devdb.sample.policy import NotePolicy
from devdb.sample.wiring import note_commands
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.main import create_app
from app.shared.errors import Forbidden
from app.shared.http.writes import AnonymousWrites, SignedInWrites, event_intake_from
from app.shared.request_context import Actor, ActorKind, RequestContext
from app.shared.sensitive import SensitiveValue

SEALED = {"title": "Sealed", "body": "inside", "passphrase": "open sesame"}


def write_sealed(caller) -> str:
    return caller.send("POST", "/notes", SEALED).json()["id"]


def guess(caller, note_id: str, passphrase: str, key: str | None = None):
    return caller.send("POST", f"/notes/{note_id}/unseal", {"passphrase": passphrase}, key=key)


def test_someone_not_signed_in_can_write(client, query) -> None:
    response = client.post(
        "/notes/suggestions", json={"text": "Longer hours"}, headers={"Idempotency-Key": "k" * 16}
    )

    assert response.status_code == 201
    assert query("SELECT actor_kind, actor_id, organisation_id FROM audit_entry") == [
        ("anonymous", None, None)
    ]


def test_a_public_write_still_needs_a_key_and_runs_once(client, rows) -> None:
    body = {"text": "Longer hours"}
    assert client.post("/notes/suggestions", json=body).status_code == 422
    headers = {"Idempotency-Key": uuid4().hex}
    client.post("/notes/suggestions", json=body, headers=headers)
    client.post("/notes/suggestions", json=body, headers=headers)

    assert rows("note_suggestion") == 1


def test_a_withheld_response_is_never_stored(client, query) -> None:
    headers = {"Idempotency-Key": uuid4().hex}
    first = client.post("/notes/suggestions", json={"text": "Hi"}, headers=headers)
    again = client.post("/notes/suggestions", json={"text": "Hi"}, headers=headers)

    token = first.json()["follow_up_token"]
    ((stored,),) = query("SELECT response::text FROM idempotency_record")
    assert token not in stored
    assert (again.status_code, again.json()["error"]["code"]) == (409, "response_not_kept")
    assert token not in again.text


def test_a_device_writes_without_a_key_and_a_repeat_is_harmless(client, query) -> None:
    device = str(uuid4())
    replies = [
        client.post(
            "/notes/readings",
            json={"sequence": 1, "text": text},
            headers={"X-Sample-Device": device},
        ).json()
        for text in ("first", "changed later")
    ]

    assert replies == [{"accepted": True}, {"accepted": False}]
    assert query("SELECT text FROM note_reading") == [("first",)]
    assert query("SELECT actor_kind, actor_id::text FROM audit_entry") == [("device", device)]


def test_a_device_without_credentials_is_refused(client, rows) -> None:
    response = client.post("/notes/readings", json={"sequence": 1, "text": "x"})

    assert response.status_code == 401
    assert rows("note_reading") == 0


def test_the_event_intake_refuses_a_person() -> None:
    intake = event_intake_from(lambda: Actor.person(uuid4(), uuid4()))
    with pytest.raises(TypeError, match="devices and providers"):
        intake(None, None, Actor.person(uuid4(), uuid4()))


def test_commands_run_outside_http(client, api, clock, query) -> None:
    organisation = uuid4()
    context = RequestContext(Actor.system(organisation), "job-1", clock)
    with api.state.kernel.transactions.begin(context) as uow:
        note = note_commands(uow).write(WriteNote("Nightly", "job"))
    everywhere = RequestContext(Actor.system(), "job-2", clock)
    with api.state.kernel.transactions.begin(everywhere) as uow:
        note_commands(uow).archive(ArchiveNote(note.id, 1))

    assert query("SELECT status, organisation_id FROM note") == [("archived", organisation)]
    assert query("SELECT DISTINCT actor_kind FROM audit_entry") == [("system",)]


@pytest.mark.parametrize("kind", [ActorKind.PERSON, ActorKind.DEVICE])
def test_people_and_devices_must_be_identified(kind: ActorKind) -> None:
    with pytest.raises(ValueError, match="needs an id"):
        Actor(kind)


def test_a_refusal_keeps_its_counter_and_audit(caller, query) -> None:
    note_id = write_sealed(caller)

    refused = guess(caller, note_id, "wrong one")

    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "wrong_guess")
    assert query("SELECT wrong_guesses FROM note") == [(1,)]
    assert ("note.unseal_refused",) in query("SELECT action FROM audit_entry")


def test_wrong_guesses_lock_the_seal(caller) -> None:
    note_id = write_sealed(caller)
    codes = [guess(caller, note_id, "wrong one").json()["error"]["code"] for _ in range(4)]

    assert codes == ["wrong_guess"] * 3 + ["seal_locked"]
    assert guess(caller, note_id, "open sesame").json()["error"]["code"] == "seal_locked"


def test_a_replayed_refusal_is_not_counted_twice(caller, query) -> None:
    note_id = write_sealed(caller)
    key = uuid4().hex
    first = guess(caller, note_id, "wrong one", key)
    again = guess(caller, note_id, "wrong one", key)

    assert (again.status_code, again.json()["error"]["code"]) == (403, "wrong_guess")
    assert again.headers["Idempotency-Replayed"] == "true"
    assert query("SELECT wrong_guesses FROM note") == [(1,)]
    references = {response.json()["error"]["reference"] for response in (first, again)}
    assert references == {first.headers["X-Request-Id"], again.headers["X-Request-Id"]}


def test_a_rebuilt_response_stores_only_what_the_route_keeps(caller, query) -> None:
    note_id = write_sealed(caller)
    key = uuid4().hex
    first = guess(caller, note_id, "open sesame", key)
    again = guess(caller, note_id, "open sesame", key)

    assert first.status_code == 200
    assert first.json() == again.json()
    kept = query("SELECT response FROM idempotency_record WHERE response ? 'kept'")
    assert kept == [({"status_code": 200, "kept": {"note_id": note_id}},)]


def test_replay_after_revocation_is_refused(caller, monkeypatch) -> None:
    path = f"/notes/{caller.write_note()['id']}"
    key = uuid4().hex
    change = {"version": 1, "title": "Changed"}
    assert caller.send("PATCH", path, change, key=key).status_code == 200

    def revoked(self, actor) -> None:
        raise Forbidden

    monkeypatch.setattr(NotePolicy, "scope", revoked)
    replay = caller.send("PATCH", path, change, key=key)

    assert replay.status_code == 403
    assert "Changed" not in replay.text


class Leaky(BaseModel):
    pickup_code: str


class Narrow(BaseModel):
    title: str


def probe_app(database):
    from devdb.callers import settings_for

    router = APIRouter()

    @router.post("/leaky")
    def leaky(writes: AnonymousWrites):
        return writes.run(lambda uow: {"pickup_code": "XK39PQ7M"}, view=Leaky)

    @router.post("/narrow")
    def narrow(writes: SignedInWrites):
        row = {"title": "shown", "organisation_id": "hidden"}
        return writes.run(lambda uow: row, permit=lambda uow: None, view=Narrow)

    return create_app(settings_for(database), routers=[router])


def test_a_route_cannot_store_a_code_by_accident(database, rows, capsys) -> None:
    with TestClient(probe_app(database)) as client:
        response = client.post("/leaky", headers={"Idempotency-Key": "k" * 16})

    assert response.status_code == 500
    assert rows("idempotency_record") == 0
    output = capsys.readouterr().out
    assert SensitiveValue.__name__ in output
    assert "XK39PQ7M" not in output


def test_a_write_returns_only_what_the_view_declares(caller, database) -> None:
    with TestClient(probe_app(database)) as client:
        headers = {**caller.headers, "Idempotency-Key": "k" * 16}
        response = client.post("/narrow", headers=headers)

    assert response.json() == {"title": "shown"}
