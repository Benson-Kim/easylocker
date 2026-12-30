import logging
import signal
import subprocess
import sys
import threading
import time
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.deliveries import consumer, every
from devdb.sample.consumers import SAMPLE_CONSUMERS
from devdb.sample.events import NOTE_WRITTEN
from sqlalchemy import insert, text

from app.shared.consumers import Consumers, Lane
from app.shared.idempotency import IdempotencyRow
from app.shared.jobs import Job
from app.shared.ports import Subject
from app.shared.uow import Transactions
from worker.__main__ import chosen_lanes
from worker.delivery import LaneWorker
from worker.housekeeping import Housekeeping
from worker.runner import EXIT_STUCK, Runner


class running:
    """Runs a runner on a thread for the length of a with block."""

    def __init__(self, runner: Runner) -> None:
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=runner.run, args=(self._stop,), kwargs={"watch_every": 0.05}
        )

    def __enter__(self) -> None:
        self._thread.start()

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join(30)
        assert not self._thread.is_alive()


def test_a_blocked_message_lane_does_not_delay_an_unlock(sessions, clock, enqueue) -> None:
    provider_answers = threading.Event()
    waiting = threading.Semaphore(0)
    unlocked = threading.Event()

    def stuck_sms(message, work) -> None:
        waiting.release()
        provider_answers.wait(30)

    sms = consumer(stuck_sms, name="sms", lane=Lane.MESSAGE)
    unlock = consumer(lambda message, work: unlocked.set(), name="unlock", lane=Lane.UNLOCK)
    for _ in range(10):
        enqueue(sms)
    consumers = Consumers([sms, unlock])
    runner = Runner(
        Transactions(sessions, consumers), consumers, clock, lanes=[Lane.MESSAGE, Lane.UNLOCK]
    )

    with running(runner):
        try:
            for _ in range(4):
                assert waiting.acquire(timeout=20)
            enqueue(unlock)
            assert unlocked.wait(20)
            assert not provider_answers.is_set()
        finally:
            provider_answers.set()


def test_a_failing_lane_does_not_spend_another_lanes_retries(sessions, clock, enqueue) -> None:
    def fail(message, work) -> None:
        raise TimeoutError

    sms = consumer(fail, name="sms", lane=Lane.MESSAGE)
    payment = consumer(fail, name="payment", lane=Lane.PAYMENT)
    consumers = Consumers([sms, payment])
    runner = Runner(Transactions(sessions, consumers), consumers, clock)
    by_lane = {worker._lane: worker for worker in runner._workers}
    for _ in range(61):
        enqueue(sms)
    enqueue(payment)
    for _ in range(61):
        by_lane[Lane.MESSAGE].deliver_next()
    by_lane[Lane.PAYMENT].deliver_next()
    clock.advance(timedelta(seconds=2))
    while by_lane[Lane.MESSAGE].deliver_next():
        pass

    assert by_lane[Lane.PAYMENT].deliver_next()


def test_the_loop_survives_any_failure(sessions, clock, enqueue, monkeypatch, caplog) -> None:
    delivered = threading.Event()
    sample = consumer(lambda message, work: delivered.set())
    enqueue(sample)
    consumers = Consumers([sample])
    worker = LaneWorker(
        Transactions(sessions, consumers), consumers, clock, idle_wait=timedelta(milliseconds=10)
    )
    claim = worker._claim
    failures = [RuntimeError("odd"), RecursionError()]

    def flaky():
        if failures:
            raise failures.pop()
        return claim()

    monkeypatch.setattr(worker, "_claim", flaky)
    stop = threading.Event()
    thread = threading.Thread(target=worker.run, args=(stop,))
    with caplog.at_level(logging.ERROR):
        thread.start()
        try:
            assert delivered.wait(20)
        finally:
            stop.set()
            thread.join(20)
    assert [record.msg for record in caplog.records] == ["worker.loop_failed"] * 2


def test_an_overrunning_handler_is_reported_then_ends_the_process(
    sessions, clock, enqueue, caplog
) -> None:
    release, exited = threading.Event(), threading.Event()
    codes = []

    def abort(code: int) -> None:
        codes.append(code)
        exited.set()
        release.set()

    sample = consumer(
        lambda message, work: release.wait(30) and None, timeout=timedelta(milliseconds=50)
    )
    enqueue(sample)
    consumers = Consumers([sample])
    runner = Runner(
        Transactions(sessions, consumers),
        consumers,
        clock,
        lanes=[Lane.DEFAULT],
        stuck_after=timedelta(seconds=1),
        abort=abort,
    )
    with caplog.at_level(logging.ERROR), running(runner):
        assert exited.wait(20)

    events = [record.msg for record in caplog.records]
    assert events.count("worker.handler_overran") == 1
    assert "worker.handler_stuck" in events
    assert codes[0] == EXIT_STUCK


def test_a_dead_thread_ends_the_process(sessions, clock) -> None:
    codes = []
    runner = Runner(
        Transactions(sessions, Consumers()), Consumers(), clock, lanes=[], abort=codes.append
    )
    runner.watch([threading.Thread()])

    assert codes == [EXIT_STUCK]


def test_the_purge_removes_every_expired_record(sessions, clock) -> None:
    now = clock.now()
    with sessions.begin() as session:
        session.execute(
            insert(IdempotencyRow),
            [
                {
                    "id": uuid4(),
                    "key": f"key-{number}",
                    "scope": "s",
                    "request_hash": b"",
                    "request_hash_key_version": 1,
                    "response": {},
                    "expires_at": now + timedelta(days=1 if number < 3 else 0),
                    "created_at": now,
                    "updated_at": now,
                }
                for number in range(28)
            ],
        )

    assert (
        Housekeeping(Transactions(sessions, Consumers()), Consumers(), clock, batch=10).purge()
        == 25
    )
    with sessions() as session:
        assert session.scalar(text("SELECT count(*) FROM idempotency_record")) == 3


def test_lanes_are_chosen_on_the_command_line(capsys) -> None:
    assert chosen_lanes([]) == list(Lane)
    assert chosen_lanes(["--lanes", "payment", "unlock"]) == [Lane.UNLOCK, Lane.PAYMENT]
    with pytest.raises(SystemExit):
        chosen_lanes(["--lanes", "sms"])
    capsys.readouterr()


SAMPLE_WORKER = """
import sys
from devdb.sample.consumers import SAMPLE_CONSUMERS
from worker.__main__ import main

main(sys.argv[1:], SAMPLE_CONSUMERS)
"""


def test_the_worker_process_starts_delivers_and_ends_on_sigterm(
    database, sessions, context, clock
) -> None:
    note_id = uuid4()
    clock.advance(timedelta(days=-3650))
    with Transactions(sessions, SAMPLE_CONSUMERS).begin(context) as uow:
        uow.outbox.enqueue(
            NOTE_WRITTEN,
            {"version": 1},
            subject=Subject("note", note_id),
        )
    process = subprocess.Popen(  # noqa: S603
        [sys.executable, "-c", SAMPLE_WORKER, "--lanes", "bulk"],
        env={"DATABASE_URL": database.app_url, "ENVIRONMENT": "test", "PATH": ""},
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline and every(sessions)[0].done_at is None:
            time.sleep(0.1)
        process.send_signal(signal.SIGTERM)
        output, _ = process.communicate(timeout=20)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()

    assert process.returncode == 0
    assert '"request_id": "request-1"' in output
    with sessions() as session:
        assert session.execute(text("SELECT note_id, topic FROM note_feed")).all() == [
            (note_id, "note.written")
        ]


def test_a_worker_backs_off_while_the_database_is_down(sessions, clock) -> None:
    worker = LaneWorker(Transactions(sessions, Consumers()), Consumers(), clock)

    waits = [worker._wait_after(failures).total_seconds() for failures in (0, 1, 2, 3, 4, 5000)]
    assert waits == [1, 2, 4, 8, 10, 10]


def test_healthy_deliveries_finish_before_a_stuck_one_ends_the_process(
    sessions, clock, enqueue
) -> None:
    release, exited, unlocking = threading.Event(), threading.Event(), threading.Event()
    done_at_exit, claimed_after = [], []

    def unlock_slowly(message, work) -> None:
        if unlocking.is_set():
            claimed_after.append(message.id)
        unlocking.set()
        time.sleep(2)

    def abort(code: int) -> None:
        done_at_exit.extend(row.consumer for row in every(sessions) if row.done_at)
        exited.set()
        release.set()

    stuck = consumer(lambda message, work: release.wait(30) and None, name="feed", lane=Lane.BULK)
    healthy = consumer(unlock_slowly, name="unlock", lane=Lane.UNLOCK, max_threads=1)
    enqueue(stuck)
    enqueue(healthy)
    enqueue(healthy)
    consumers = Consumers([stuck, healthy])
    runner = Runner(
        Transactions(sessions, consumers),
        consumers,
        clock,
        lanes=[Lane.BULK, Lane.UNLOCK],
        stuck_after=timedelta(seconds=1),
        abort=abort,
    )
    with running(runner):
        assert exited.wait(20)

    assert done_at_exit == ["unlock"]
    assert claimed_after == []


def test_one_consumer_leaves_a_thread_for_the_others(sessions, clock, enqueue) -> None:
    release = threading.Event()
    holding = threading.Semaphore(0)
    sent = threading.Event()

    def hang(message, work) -> None:
        holding.release()
        release.wait(30)

    slow = consumer(hang, name="sms", lane=Lane.MESSAGE)
    other = consumer(lambda message, work: sent.set(), name="email", lane=Lane.MESSAGE)
    for _ in range(8):
        enqueue(slow)
    consumers = Consumers([slow, other])
    runner = Runner(Transactions(sessions, consumers), consumers, clock, lanes=[Lane.MESSAGE])
    with running(runner):
        try:
            for _ in range(3):
                assert holding.acquire(timeout=20)
            enqueue(other)
            assert sent.wait(20)
            assert not holding.acquire(blocking=False)
        finally:
            release.set()


def test_messages_nobody_here_can_take_are_counted(sessions, clock, enqueue, caplog) -> None:
    known = consumer(lambda message, work: None, name="known")
    gone = consumer(lambda message, work: None, name="gone")
    enqueue(known)
    enqueue(gone)
    enqueue(gone)
    transactions = Transactions(sessions, Consumers([known]))
    with caplog.at_level(logging.WARNING):
        assert Housekeeping(transactions, Consumers([known]), clock).count_unknown() == 2

    (record,) = caplog.records
    assert record.msg == "outbox.unknown_waiting"
    assert record.fields == {"consumer": "gone", "topic": "parcel.sample", "rows": 2}


def test_a_failing_job_does_not_stop_the_others(sessions, clock, caplog) -> None:
    def fail(*_: object) -> int:
        raise RuntimeError("no luck")

    ran = []
    jobs = [Job("first", fail), Job("second", lambda *_: ran.append(1) or 3)]
    transactions = Transactions(sessions, Consumers())

    with caplog.at_level(logging.INFO):
        Housekeeping(transactions, Consumers(), clock, jobs=jobs).run_jobs()

    assert ran == [1]
    assert [record.msg for record in caplog.records] == ["job.failed", "job.done"]
