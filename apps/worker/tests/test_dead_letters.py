import json
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.deliveries import Recorder, consumer, every
from sqlalchemy import text

from app.shared.consumers import Consumers, PermanentFailure
from app.shared.dead_letters import DeadLetters
from app.shared.errors import Conflict, NotFound
from app.shared.ports import Subject
from app.shared.retry import RetryPolicy
from app.shared.uow import Transactions
from worker import dead_letters
from worker.delivery import LaneWorker

WHO = {"operator": "asha", "reason": "provider is back"}


@pytest.fixture
def buried(sessions, clock, context, enqueue):
    """One dead message with a second waiting behind it, and the worker that delivers them."""
    handler = Recorder(PermanentFailure())
    ordered = consumer(
        handler, ordered=True, retry=RetryPolicy(give_up_after=timedelta(minutes=10))
    )
    subject = Subject("parcel", uuid4())
    for number in (1, 2):
        enqueue(ordered, subject=subject, n=number)
    consumers = Consumers([ordered])
    transactions = Transactions(sessions, consumers)
    worker = LaneWorker(transactions, consumers, clock)
    assert worker.deliver_next()
    assert not worker.deliver_next()
    clock.advance(timedelta(days=2))
    return handler, worker, transactions


def test_a_requeued_message_gets_a_fresh_window_and_unblocks_its_subject(
    buried, sessions, context
) -> None:
    handler, worker, transactions = buried
    with transactions.begin(context) as uow:
        (letter,) = DeadLetters(uow).listing()
        assert (letter.consumer, letter.last_error) == ("sample", "PermanentFailure")
        DeadLetters(uow).requeue(letter.id, **WHO)

    row = every(sessions)[0]
    assert (row.window_attempts, row.dead, row.due_since) == (0, False, context.now())
    assert worker.deliver_next()
    assert worker.deliver_next()
    assert [message.payload["n"] for message in handler.messages] == [1, 1, 2]


def test_a_requeued_message_is_not_a_first_attempt(buried, sessions, context) -> None:
    handler, worker, transactions = buried
    with transactions.begin(context) as uow:
        DeadLetters(uow).requeue(DeadLetters(uow).listing()[0].id, **WHO)
    assert worker.deliver_next()

    first, again = handler.messages
    assert (first.attempt, first.redelivered) == (1, False)
    assert (again.id, again.attempt, again.redelivered) == (first.id, 2, True)


def test_a_skipped_message_is_never_sent_and_unblocks_its_subject(buried, context) -> None:
    handler, worker, transactions = buried
    with transactions.begin(context) as uow:
        DeadLetters(uow).skip(DeadLetters(uow).listing()[0].id, **WHO)
        assert DeadLetters(uow).listing() == []

    assert worker.deliver_next()
    assert not worker.deliver_next()
    assert [message.payload["n"] for message in handler.messages] == [1, 2]


@pytest.mark.parametrize("action", ["requeue", "skip"])
def test_both_actions_are_audited(buried, sessions, context, action: str) -> None:
    with buried[2].begin(context) as uow:
        letters = DeadLetters(uow)
        getattr(letters, action)(letters.listing()[0].id, **WHO)

    with sessions() as session:
        ((recorded, snapshot),) = session.execute(text("SELECT action, snapshot FROM audit_entry"))
    assert recorded == {"requeue": "outbox.requeued", "skip": "outbox.skipped"}[action]
    assert (snapshot["operator"], snapshot["reason"]) == ("asha", "provider is back")


def test_only_dead_letters_can_be_requeued(buried, sessions, context) -> None:
    waiting = every(sessions)[1].id
    with buried[2].begin(context) as uow:
        with pytest.raises(Conflict):
            DeadLetters(uow).requeue(waiting, **WHO)
        with pytest.raises(NotFound):
            DeadLetters(uow).requeue(uuid4(), **WHO)


@pytest.fixture
def command(database, monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", database.app_url)
    monkeypatch.setenv("ENVIRONMENT", "test")

    def run(*arguments: str) -> tuple[int, str]:
        code = dead_letters.main(arguments)
        return code, capsys.readouterr().out

    return run


@pytest.mark.usefixtures("buried")
def test_the_command_lists_and_requeues(sessions, command) -> None:
    code, listed = command("list", "--consumer", "sample")
    assert (code, command("list", "--consumer", "other")) == (0, (0, ""))
    letter = json.loads(listed)
    named = ("--operator", "asha", "--reason", "provider is back")

    assert command("requeue", letter["id"], str(uuid4()), *named)[0] == 1
    assert every(sessions)[0].dead
    assert command("requeue", letter["id"], *named)[0] == 0
    assert not every(sessions)[0].dead


def test_the_command_wants_a_name_and_a_reason(command) -> None:
    with pytest.raises(SystemExit):
        command("skip", str(uuid4()))
