from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from typing import Annotated
from uuid import uuid4

import pytest
from devdb.callers import settings_for, stub_sign_in
from devdb.sample.commands import ArchiveNote, WriteNote
from devdb.sample.policy import NotePolicy
from devdb.sample.router import ReadingView
from devdb.sample.wiring import note_commands, submission_commands
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import text

from app.main import create_app
from app.shared.errors import Forbidden, TooManyRequests, Unavailable
from app.shared.http.batches import MAX_EVENTS_PER_BATCH
from app.shared.http.dependencies import CurrentKernel
from app.shared.http.middleware import MAX_BODY_BYTES
from app.shared.http.writes import (
    AnonymousWrites,
    EventIntake,
    Replay,
    SignedInWrites,
    event_intake_from,
    replays,
)
from app.shared.outcomes import Refused
from app.shared.reference import reference_for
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
    assert references == {
        reference_for(response.headers["X-Request-Id"]) for response in (first, again)
    }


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
    router = APIRouter()

    @router.post("/leaky")
    def leaky(writes: AnonymousWrites):
        return writes.run(lambda uow: {"pickup_code": "XK39PQ7M"}, view=Leaky)

    @router.post("/narrow")
    def narrow(writes: SignedInWrites):
        row = {"title": "shown", "organisation_id": "hidden"}
        return writes.run(lambda uow: row, permit=lambda uow: None, view=Narrow)

    return create_app(settings_for(database), routers=[router], authenticate=stub_sign_in)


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


def test_a_view_with_a_code_is_refused_when_the_route_is_declared(database) -> None:
    class Nested(BaseModel):
        parcels: list[Leaky] | None

    router = APIRouter()

    @router.post("/leaky", response_model=Nested)
    def leaky(writes: AnonymousWrites):
        return writes.run(lambda uow: {"parcels": []}, view=Nested)

    with pytest.raises(SensitiveValue, match=r"/leaky would store Leaky\.pickup_code"):
        create_app(settings_for(database), routers=[router])


def test_signed_in_checks_do_not_starve_the_writes_they_guard(database, rows) -> None:
    router = APIRouter()
    together = Barrier(30)

    def authenticate(kernel: CurrentKernel) -> Actor:
        kernel.read(lambda session: session.execute(text("SELECT pg_sleep(0.05)")))
        return Actor.device(uuid4(), None)

    @router.post("/checked")
    def checked(intake: Annotated[EventIntake, Depends(event_intake_from(authenticate))]):
        accepted = intake.apply(
            lambda uow: submission_commands(uow).record_reading(1, "text") is not None
        )
        return intake.answer({"accepted": accepted}, view=ReadingView)

    with TestClient(create_app(settings_for(database), routers=[router])) as client:

        def call(_: int) -> int:
            together.wait(30)
            return client.post("/checked").status_code

        with ThreadPoolExecutor(30) as pool:
            assert list(pool.map(call, range(30))) == [200] * 30
    assert rows("note_reading") == 30


def test_a_revoked_device_is_refused(client, database, rows) -> None:
    device = uuid4()
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("INSERT INTO note_revoked_device VALUES (%s, now())", [device])
        connection.commit()

    response = client.post(
        "/notes/readings",
        json={"sequence": 1, "text": "x"},
        headers={"X-Sample-Device": str(device)},
    )

    assert response.status_code == 401
    assert rows("note_reading") == 0


def send_batch(client, device: str, texts: list[str]):
    readings = [{"sequence": number, "text": text} for number, text in enumerate(texts, 1)]
    return client.post(
        "/notes/readings/batch", json={"readings": readings}, headers={"X-Sample-Device": device}
    )


def test_one_bad_event_does_not_stop_the_queue(client, query) -> None:
    device = str(uuid4())
    texts = ["one", "two", "bad \x00 byte", "four", "five", "six"]
    replies = [send_batch(client, device, texts) for _ in range(2)]

    outcomes = ["applied", "applied", "quarantined", "applied", "applied", "applied"]
    for reply in replies:
        assert reply.status_code == 200
        assert [item["outcome"] for item in reply.json()["results"]] == outcomes
        assert [item["sequence"] for item in reply.json()["results"]] == [1, 2, 3, 4, 5, 6]
    assert query("SELECT sequence FROM note_reading ORDER BY sequence") == [
        (1,),
        (2,),
        (4,),
        (5,),
        (6,),
    ]
    assert query("SELECT sequence, received, reason FROM note_quarantined_reading") == [
        (3, b"bad \x00 byte", "unstorable")
    ]


def test_an_unwell_service_quarantines_nothing(api, client, clock, rows) -> None:
    intake = EventIntake(
        api.state.kernel, RequestContext(Actor.device(uuid4(), None), "request-1", clock)
    )

    def busy(uow, event) -> None:
        raise Unavailable

    with pytest.raises(Unavailable):
        intake.apply_each([1], busy, lambda uow, event, reason: pytest.fail("quarantined"))


def test_the_contract_states_the_batch_limits(client, api) -> None:
    document = api.openapi()
    readings = document["components"]["schemas"]["ReadingBatch"]["properties"]["readings"]
    assert readings["maxItems"] == MAX_EVENTS_PER_BATCH
    refusal = document["paths"]["/notes/readings/batch"]["post"]["responses"]["413"]
    assert str(MAX_BODY_BYTES) in refusal["description"]
    too_many = send_batch(client, str(uuid4()), ["x"] * (MAX_EVENTS_PER_BATCH + 1))
    assert too_many.status_code == 422


def throttled_app(database, clock, answer):
    router = APIRouter()

    @router.post("/throttled")
    def throttled(writes: AnonymousWrites):
        return writes.run(lambda uow: answer(), view=Narrow)

    return create_app(settings_for(database), clock, routers=[router])


def test_a_throttled_write_says_when_to_come_back(database, clock) -> None:
    waits = [timedelta(seconds=90)]

    def answer():
        return Refused(TooManyRequests(waits.pop())) if waits else {"title": "done"}

    headers = {"Idempotency-Key": "k" * 16}
    with TestClient(throttled_app(database, clock, answer)) as client:
        first = client.post("/throttled", headers=headers)
        clock.advance(timedelta(seconds=30))
        early = client.post("/throttled", headers=headers)
        clock.advance(timedelta(seconds=60))
        later = client.post("/throttled", headers=headers)

    assert (first.status_code, first.headers["Retry-After"]) == (429, "90")
    assert first.json()["error"]["code"] == "too_many_requests"
    assert (early.status_code, early.headers["Retry-After"]) == (429, "60")
    assert (later.status_code, later.json()) == (200, {"title": "done"})


def test_a_raised_throttle_also_says_when(database, clock) -> None:
    def answer():
        raise TooManyRequests(timedelta(seconds=1.2))

    with TestClient(throttled_app(database, clock, answer)) as client:
        response = client.post("/throttled", headers={"Idempotency-Key": "k" * 16})

    assert (response.status_code, response.headers["Retry-After"]) == (429, "2")


class SignIn(BaseModel):
    sign_in_id: str
    access_token: str


def test_a_lost_sign_in_answer_is_replaced_not_stored(database, query) -> None:
    """The pattern for one-time answers: the repeat keeps the session and gets a new token."""
    router = APIRouter()
    tokens: dict[str, str] = {}

    def issue(sign_in_id: str) -> SignIn:
        tokens[sign_in_id] = f"token-{uuid4().hex}"
        return SignIn(sign_in_id=sign_in_id, access_token=tokens[sign_in_id])

    @router.post("/sign-in", response_model=SignIn)
    @replays(
        Replay.rebuilt(
            keep=lambda answer: {"sign_in_id": answer.sign_in_id},
            load=lambda uow, kept: issue(kept["sign_in_id"]),
        )
    )
    def sign_in(writes: AnonymousWrites):
        return writes.run(lambda uow: issue(uuid4().hex), view=SignIn)

    headers = {"Idempotency-Key": "k" * 16}
    with TestClient(create_app(settings_for(database), routers=[router])) as client:
        first, again = (client.post("/sign-in", headers=headers).json() for _ in range(2))

    assert first["sign_in_id"] == again["sign_in_id"]
    assert first["access_token"] != again["access_token"]
    assert tokens == {again["sign_in_id"]: again["access_token"]}
    ((stored,),) = query("SELECT response::text FROM idempotency_record")
    assert "token-" not in stored
