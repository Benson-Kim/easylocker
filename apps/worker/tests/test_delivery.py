import signal
import subprocess
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.shared.outbox import OutboxRow
from app.shared.ports import AuditRecord
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import unit_of_work
from worker.delivery import OutboxWorker, PermanentFailure, Timing
from worker.retry import RetryBudget, RetryPolicy

TOPIC = "parcel.sample"
LEASE = Timing().lease


class Recorder:
    def __init__(self, *failures: Exception) -> None:
        self.messages = []
        self._failures = list(failures)

    def __call__(self, message, timeout) -> None:
        self.messages.append(message)
        if self._failures:
            raise self._failures.pop(0)


@pytest.fixture
def context(clock) -> RequestContext:
    return RequestContext(Actor(uuid4(), uuid4()), "request-1", clock)


@pytest.fixture
def enqueue(sessions, context):
    def put(topic: str = TOPIC, **payload) -> None:
        with unit_of_work(sessions, context) as uow:
            uow.outbox.enqueue(topic, payload)

    return put


@pytest.fixture
def stored(sessions):
    def read() -> OutboxRow:
        with sessions() as session:
            return session.scalars(select(OutboxRow)).one()

    return read


def build(sessions, clock, handler, **options) -> OutboxWorker:
    options.setdefault("policy", RetryPolicy(jitter=lambda: 1.0))
    return OutboxWorker(sessions, {TOPIC: handler}, clock, **options)


def test_a_committed_row_is_delivered_once(sessions, clock, enqueue, stored) -> None:
    enqueue(parcel="p1")
    handler = Recorder()
    worker = build(sessions, clock, handler)

    assert worker.deliver_next()
    assert not worker.deliver_next()
    (message,) = handler.messages
    assert (message.topic, message.payload, message.request_id, message.attempt) == (
        TOPIC,
        {"parcel": "p1"},
        "request-1",
        1,
    )
    assert stored().done_at == clock.now()


def test_rollback_sends_nothing(sessions, clock, context) -> None:
    def fail_after_enqueueing() -> None:
        with unit_of_work(sessions, context) as uow:
            uow.audit.record(AuditRecord("parcel.booked", "parcel", uuid4(), {}))
            uow.outbox.enqueue(TOPIC, {})
            uow.session.flush()
            raise RuntimeError("the business rule failed")

    with pytest.raises(RuntimeError):
        fail_after_enqueueing()

    handler = Recorder()
    assert not build(sessions, clock, handler).deliver_next()
    assert handler.messages == []


def test_nothing_is_visible_before_the_commit(sessions, clock, context) -> None:
    handler = Recorder()
    worker = build(sessions, clock, handler)
    with unit_of_work(sessions, context) as uow:
        uow.outbox.enqueue(TOPIC, {})
        uow.session.flush()
        assert not worker.deliver_next()

    assert worker.deliver_next()


def test_a_row_waits_until_it_is_due(sessions, clock, context) -> None:
    with unit_of_work(sessions, context) as uow:
        uow.outbox.enqueue(TOPIC, {}, available_at=clock.now() + timedelta(minutes=5))
    worker = build(sessions, clock, Recorder())

    assert not worker.deliver_next()
    clock.advance(timedelta(minutes=5))
    assert worker.deliver_next()


def test_a_failure_is_retried_after_the_backoff(sessions, clock, enqueue, stored) -> None:
    enqueue()
    handler = Recorder(TimeoutError(), TimeoutError())
    worker = build(sessions, clock, handler)

    assert worker.deliver_next()
    assert (stored().last_error, stored().done_at) == ("TimeoutError", None)
    assert not worker.deliver_next()
    clock.advance(timedelta(seconds=2))
    assert worker.deliver_next()
    clock.advance(timedelta(seconds=2))
    assert not worker.deliver_next()
    clock.advance(timedelta(seconds=2))
    assert worker.deliver_next()

    assert [message.attempt for message in handler.messages] == [1, 2, 3]
    assert len({message.id for message in handler.messages}) == 1
    assert (stored().last_error, stored().done_at) == (None, clock.now())


def test_a_row_is_dead_lettered_after_the_last_attempt(sessions, clock, enqueue, stored) -> None:
    enqueue()
    handler = Recorder(*[ConnectionError() for _ in range(9)])
    worker = build(sessions, clock, handler, policy=RetryPolicy(max_attempts=3))

    for _ in range(6):
        worker.deliver_next()
        clock.advance(timedelta(hours=1))

    assert len(handler.messages) == 3
    assert (stored().dead, stored().last_error, stored().done_at) == (True, "ConnectionError", None)


def test_a_permanent_failure_is_not_retried(sessions, clock, enqueue, stored) -> None:
    enqueue()
    build(sessions, clock, Recorder(PermanentFailure())).deliver_next()

    assert stored().dead


def test_an_unknown_topic_is_retried_so_a_newer_worker_can_take_it(
    sessions, clock, enqueue, stored
) -> None:
    enqueue("parcel.future")
    assert build(sessions, clock, Recorder()).deliver_next()

    assert (stored().dead, stored().last_error) == (False, "NoHandler")


def test_an_exhausted_budget_holds_retries_but_not_new_work(sessions, clock, enqueue) -> None:
    handler = Recorder(TimeoutError(), TimeoutError())
    worker = build(sessions, clock, handler, budget=RetryBudget(per_minute=1))
    enqueue(n=1)
    enqueue(n=2)
    worker.deliver_next()
    worker.deliver_next()
    clock.advance(timedelta(seconds=10))

    assert worker.deliver_next()
    assert not worker.deliver_next()
    enqueue(n=3)
    assert worker.deliver_next()
    assert handler.messages[-1].payload == {"n": 3}
    clock.advance(timedelta(minutes=1))
    assert worker.deliver_next()


def test_parallel_workers_share_rows_without_overlap(sessions, clock, enqueue) -> None:
    for number in range(24):
        enqueue(n=number)
    delivered: Counter[int] = Counter()
    overlapping = threading.Barrier(4)

    def drain(_: int) -> None:
        first = True

        def handler(message, timeout) -> None:
            nonlocal first
            if first:
                first = False
                overlapping.wait(10)
            delivered[message.payload["n"]] += 1

        worker = build(sessions, clock, handler)
        while worker.deliver_next():
            pass

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(drain, range(4)))

    assert delivered == Counter(range(24))


def test_a_worker_that_outlived_its_lease_changes_nothing(sessions, clock, enqueue, stored) -> None:
    enqueue()
    second = Recorder()

    def slow(message, timeout) -> None:
        clock.advance(LEASE)
        assert build(sessions, clock, second).deliver_next()
        raise TimeoutError

    build(sessions, clock, slow).deliver_next()

    assert [message.attempt for message in second.messages] == [2]
    assert (stored().done_at, stored().attempts, stored().last_error) == (clock.now(), 2, None)


KILLED_WORKER = """
import sys, time
from sqlalchemy.orm import sessionmaker
from app.shared.engine import build_engine
from devdb.clock import FrozenClock
from worker.delivery import OutboxWorker

def hang(message, timeout):
    print("delivering", flush=True)
    time.sleep(60)

sessions = sessionmaker(build_engine(sys.stdin.readline().strip()))
OutboxWorker(sessions, {"parcel.sample": hang}, FrozenClock()).deliver_next()
"""


def kill_mid_delivery(url: str) -> None:
    process = subprocess.Popen(  # noqa: S603
        [sys.executable, "-c", KILLED_WORKER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        process.stdin.write(f"{url}\n")
        process.stdin.flush()
        assert process.stdout.readline() == "delivering\n"
    finally:
        process.send_signal(signal.SIGKILL)
        process.communicate(timeout=10)


def test_a_worker_killed_mid_delivery_redelivers(
    sessions, clock, enqueue, stored, database
) -> None:
    enqueue()
    kill_mid_delivery(database.app_url)
    handler = Recorder()
    worker = build(sessions, clock, handler)

    assert (stored().attempts, stored().done_at) == (1, None)
    assert not worker.deliver_next()
    clock.advance(LEASE)
    assert worker.deliver_next()
    assert [message.attempt for message in handler.messages] == [2]
    assert stored().done_at == clock.now()


def test_a_row_that_keeps_killing_workers_is_buried(sessions, clock, enqueue, stored) -> None:
    class Killed(BaseException):
        pass

    def die(message, timeout) -> None:
        raise Killed

    enqueue()
    worker = build(sessions, clock, die, policy=RetryPolicy(max_attempts=2))
    for _ in range(2):
        with pytest.raises(Killed):
            worker.deliver_next()
        clock.advance(LEASE)

    assert worker.deliver_next()
    assert (stored().dead, stored().last_error) == (True, "LeaseExpired")


def test_the_loop_drains_and_stops_when_told(sessions, clock, enqueue, stored) -> None:
    enqueue()
    stop = threading.Event()
    delivered = threading.Event()
    worker = build(sessions, clock, lambda message, timeout: delivered.set())
    thread = threading.Thread(target=worker.run, args=(stop,))
    thread.start()
    try:
        assert delivered.wait(10)
    finally:
        stop.set()
        thread.join(10)

    assert not thread.is_alive()
    assert stored().done_at is not None


def test_the_worker_process_starts_delivers_and_ends_on_sigterm(database, sessions, clock) -> None:
    from app.shared.request_context import Actor

    context = RequestContext(Actor(uuid4(), uuid4()), "request-2", clock)
    with unit_of_work(sessions, context) as uow:
        uow.outbox.enqueue(
            "note.written", {"note_id": str(uuid4())}, available_at=clock.now().replace(year=2020)
        )
    process = subprocess.Popen(
        [sys.executable, "-m", "worker"],
        env={"DATABASE_URL": database.app_url, "PATH": ""},
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 20
        lines = []
        while time.monotonic() < deadline and not any("outbox.delivered" in x for x in lines):
            lines.append(process.stdout.readline())
        assert any('"request_id": "request-2"' in line for line in lines)
        process.send_signal(signal.SIGTERM)
        assert process.wait(10) == 0
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate()


def test_a_lease_shorter_than_two_handler_timeouts_is_refused() -> None:
    with pytest.raises(ValueError, match="lease"):
        Timing(lease=timedelta(seconds=15), handler_timeout=timedelta(seconds=10))
