import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from app.features.note.adapters import SqlNotes
from app.features.note.domain import Note
from app.shared.errors import StaleVersion
from app.shared.idempotency import StoredResponse, WriteRequest, run_once
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import unit_of_work


@pytest.fixture
def context(clock) -> RequestContext:
    return RequestContext(Actor(uuid4(), uuid4()), "request-1", clock)


@pytest.fixture
def sessions(client, api):
    return api.state.kernel.sessions


def wait_for_a_blocked_session(database) -> None:
    deadline = time.monotonic() + 1.5
    with database.cluster.connect_admin(database.name) as connection:
        while time.monotonic() < deadline:
            waiting = connection.execute(
                "SELECT count(*) FROM pg_stat_activity"
                " WHERE datname = current_database() AND wait_event_type = 'Lock'"
            ).fetchone()
            if waiting == (1,):
                return
            time.sleep(0.01)
    raise AssertionError("no session is waiting on a lock")


def test_two_edits_that_both_read_version_one_have_one_winner(sessions, context) -> None:
    organisation = context.actor.organisation_id
    note = Note.write(uuid4(), organisation, "Title", "Body", context.now())
    with unit_of_work(sessions, context) as uow:
        SqlNotes(uow.session).add(note)

    def edit(title: str, before_saving: Callable[[], None]) -> None:
        with unit_of_work(sessions, context) as uow:
            notes = SqlNotes(uow.session)
            loaded = notes.find(organisation, note.id)
            loaded.revise(1, context.now(), title, None)
            before_saving()
            notes.save(loaded, 1)

    with pytest.raises(StaleVersion):
        edit("Loser", before_saving=lambda: edit("Winner", before_saving=lambda: None))

    with sessions() as session:
        stored = SqlNotes(session).find(organisation, note.id)
    assert (stored.title, stored.version) == ("Winner", 2)


@pytest.mark.parametrize("first_fails", [False, True])
def test_a_second_request_waits_for_the_first_with_the_same_key(
    sessions, context, database, first_fails: bool
) -> None:
    request = WriteRequest(uuid4().hex, "scope", b"same")
    inside, release = threading.Event(), threading.Event()
    effects = []

    def first_work() -> StoredResponse:
        effects.append("first")
        inside.set()
        assert release.wait(5)
        if first_fails:
            raise RuntimeError("refused")
        return StoredResponse(201, "first")

    def second_work() -> StoredResponse:
        effects.append("second")
        return StoredResponse(201, "second")

    def send(work) -> StoredResponse:
        with unit_of_work(sessions, context) as uow:
            return run_once(uow.session, request, context.now(), work)

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(send, first_work)
        assert inside.wait(5)
        second = pool.submit(send, second_work)
        try:
            wait_for_a_blocked_session(database)
        finally:
            release.set()

    if first_fails:
        assert isinstance(first.exception(), RuntimeError)
        assert second.result() == StoredResponse(201, "second")
        assert effects == ["first", "second"]
    else:
        assert first.result() == StoredResponse(201, "first")
        assert second.result() == StoredResponse(201, "first", replayed=True)
        assert effects == ["first"]
