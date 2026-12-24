import threading
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import pytest
from devdb.sample.adapters import SqlNotes
from devdb.sample.domain import Note

from app.shared.errors import StaleVersion
from app.shared.idempotency import Outcome, WriteRequest, run_once
from app.shared.request_context import Actor, RequestContext
from app.shared.request_hash import RequestHasher
from app.shared.scope import Scope


@pytest.fixture
def context(clock) -> RequestContext:
    return RequestContext(Actor.person(uuid4(), uuid4()), "request-1", clock)


@pytest.fixture
def transactions(client, api):
    return api.state.kernel.transactions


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


def test_two_edits_that_both_read_version_one_have_one_winner(transactions, context) -> None:
    scope = Scope.organisation(context.actor.organisation_id)
    note = Note.write(uuid4(), scope.organisation_id, "Title", "Body", context.now())
    with transactions.begin(context) as uow:
        SqlNotes(uow.session).add(note)

    def elsewhere(work, *arguments) -> None:
        with ThreadPoolExecutor(1) as another_request:
            another_request.submit(work, *arguments).result()

    def edit(title: str, before_saving: Callable[[], None]) -> None:
        with transactions.begin(context) as uow:
            notes = SqlNotes(uow.session)
            loaded = notes.find(scope, note.id)
            loaded.revise(1, context.now(), title, None)
            before_saving()
            notes.save(scope, loaded, 1)

    with pytest.raises(StaleVersion):
        edit("Loser", before_saving=lambda: elsewhere(edit, "Winner", lambda: None))

    with transactions.begin(context) as uow:
        stored = SqlNotes(uow.session).find(scope, note.id)
    assert (stored.title, stored.version) == ("Winner", 2)


@pytest.mark.parametrize("first_fails", [False, True])
def test_a_second_request_waits_for_the_first_with_the_same_key(
    transactions, context, database, first_fails: bool
) -> None:
    request = WriteRequest(uuid4().hex, "scope", b"same", RequestHasher.parse(f"1:{'t' * 32}"))
    inside, release = threading.Event(), threading.Event()
    effects = []

    def first_work() -> Mapping[str, Any]:
        effects.append("first")
        inside.set()
        assert release.wait(5)
        if first_fails:
            raise RuntimeError("refused")
        return {"n": "first"}

    def second_work() -> Mapping[str, Any]:
        effects.append("second")
        return {"n": "second"}

    def send(work) -> Outcome:
        with transactions.begin(context) as uow:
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
        assert second.result() == Outcome({"n": "second"}, replayed=False)
        assert effects == ["first", "second"]
    else:
        assert first.result() == Outcome({"n": "first"}, replayed=False)
        assert second.result() == Outcome({"n": "first"}, replayed=True)
        assert effects == ["first"]
