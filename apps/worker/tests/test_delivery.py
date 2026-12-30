import signal
import subprocess
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.deliveries import STEADY, TOPIC, Recorder, consumer, every
from sqlalchemy import text

from app.shared.consumers import LEASE, Consumer, Consumers, Lane, PermanentFailure, RetryLater
from app.shared.errors import Conflict, NotFound, Unavailable
from app.shared.ports import AuditRecord, Subject, Topic
from app.shared.request_context import ActorKind
from app.shared.retry import RetryPolicy
from app.shared.uow import Transactions
from worker.delivery import MAX_LOST_CLAIMS, LaneWorker
from worker.retry import RetryBudget
from worker.share import ThreadShare

LATER = Topic("parcel.later")


def worker_for(sessions, clock, *consumers: Consumer, **options) -> LaneWorker:
    registry = Consumers(consumers)
    return LaneWorker(Transactions(sessions, registry), registry, clock, **options)


def drain(worker: LaneWorker) -> int:
    delivered = 0
    while worker.deliver_next():
        delivered += 1
    return delivered


def test_a_committed_event_is_delivered_once(sessions, clock, enqueue, stored, context) -> None:
    handler = Recorder()
    sample = consumer(handler)
    subject = Subject("parcel", uuid4())
    enqueue(sample, subject=subject, parcel="p1")
    worker = worker_for(sessions, clock, sample)

    assert worker.deliver_next()
    assert not worker.deliver_next()
    (message,) = handler.messages
    assert (message.topic, message.payload, message.request_id, message.attempt) == (
        TOPIC.name,
        {"parcel": "p1"},
        "request-1",
        1,
    )
    assert (message.subject, message.actor) == (subject, context.actor)
    assert stored().done_at == clock.now()


def test_rollback_sends_nothing(sessions, clock, context) -> None:
    handler = Recorder()
    sample = consumer(handler)
    transactions = Transactions(sessions, Consumers([sample]))

    def fail_after_enqueueing() -> None:
        with transactions.begin(context) as uow:
            uow.audit.record(AuditRecord("parcel.booked", Subject("parcel", uuid4()), {}))
            uow.outbox.enqueue(TOPIC, {})
            raise RuntimeError("the business rule failed")

    with pytest.raises(RuntimeError):
        fail_after_enqueueing()

    assert not worker_for(sessions, clock, sample).deliver_next()
    assert handler.messages == []


def test_nothing_is_visible_before_the_commit(sessions, clock, context) -> None:
    sample = consumer(Recorder())
    worker = worker_for(sessions, clock, sample)
    with Transactions(sessions, Consumers([sample])).begin(context) as uow:
        uow.outbox.enqueue(TOPIC, {})
        assert not worker.deliver_next()

    assert worker.deliver_next()


def test_a_row_waits_until_it_is_due(sessions, clock, enqueue) -> None:
    sample = consumer(Recorder())
    enqueue(sample, available_at=clock.now() + timedelta(minutes=5))
    worker = worker_for(sessions, clock, sample)

    assert not worker.deliver_next()
    clock.advance(timedelta(minutes=5))
    assert worker.deliver_next()


def test_each_consumer_gets_its_own_row_and_retries_alone(sessions, clock, enqueue) -> None:
    notify, settle = Recorder(TimeoutError()), Recorder()
    consumers = (consumer(notify, name="notify"), consumer(settle, name="settle"))
    enqueue(*consumers)
    worker = worker_for(sessions, clock, *consumers)

    assert drain(worker) == 2
    clock.advance(timedelta(seconds=2))
    assert drain(worker) == 1
    assert (len(notify.messages), len(settle.messages)) == (2, 1)
    rows = every(sessions)
    assert len({row.event_id for row in rows}) == 1
    assert len({row.id for row in rows}) == 2


def test_a_handler_writes_as_the_system_with_the_same_request(sessions, clock, enqueue, context):
    subject = Subject("parcel", uuid4())

    def handle(message, work) -> None:
        with work.unit_of_work() as uow:
            uow.audit.record(AuditRecord("parcel.settled", subject, {}))
            uow.outbox.enqueue(LATER, {}, subject=subject)

    follower = Recorder()
    consumers = (consumer(handle), consumer(follower, name="later", topics=(LATER,)))
    enqueue(*consumers, subject=subject)

    assert drain(worker_for(sessions, clock, *consumers)) == 2
    (message,) = follower.messages
    assert (message.request_id, message.actor.kind) == ("request-1", ActorKind.SYSTEM)
    assert message.actor.organisation_id == context.actor.organisation_id
    with sessions() as session:
        audited = session.execute(text("SELECT actor_kind, request_id FROM audit_entry")).all()
    assert audited == [("system", "request-1")]


def test_a_handler_sees_its_deadline(sessions, clock, enqueue) -> None:
    left = []

    def handle(message, work) -> None:
        clock.advance(timedelta(seconds=4))
        left.append(work.time_left())
        clock.advance(timedelta(seconds=40))
        left.append(work.time_left())

    sample = consumer(handle, timeout=timedelta(seconds=10))
    enqueue(sample)
    worker_for(sessions, clock, sample).deliver_next()

    assert left == [timedelta(seconds=6), timedelta(0)]


def test_a_failure_is_retried_after_the_backoff(sessions, clock, enqueue, stored) -> None:
    handler = Recorder(TimeoutError(), TimeoutError())
    sample = consumer(handler)
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)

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


def test_a_message_survives_an_hour_of_provider_outage(sessions, clock, enqueue, stored) -> None:
    back_at = clock.now() + timedelta(hours=1)
    attempts = []

    def handle(message, work) -> None:
        attempts.append(message.attempt)
        if clock.now() < back_at:
            raise ConnectionError

    sample = consumer(handle)
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)
    while stored().done_at is None and not stored().dead:
        worker.deliver_next()
        clock.advance(timedelta(minutes=5))

    assert not stored().dead
    assert clock.now() - back_at < timedelta(minutes=15)
    assert len(attempts) > 8


def test_a_message_is_dead_after_its_window(sessions, clock, enqueue, stored) -> None:
    handler = Recorder(*[ConnectionError() for _ in range(100)])
    sample = consumer(handler, retry=RetryPolicy(give_up_after=timedelta(minutes=10)))
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)
    for _ in range(20):
        worker.deliver_next()
        clock.advance(timedelta(minutes=1))

    assert (stored().dead, stored().last_error, stored().done_at) == (True, "ConnectionError", None)
    lived = stored().updated_at - stored().created_at
    assert timedelta(minutes=10) <= lived <= timedelta(minutes=15)


def test_a_message_that_waited_for_a_worker_still_gets_a_few_tries(
    sessions, clock, enqueue, stored
) -> None:
    sample = consumer(Recorder(TimeoutError()))
    enqueue(sample)
    clock.advance(timedelta(days=3))
    worker_for(sessions, clock, sample).deliver_next()

    assert not stored().dead


@pytest.mark.parametrize(
    ("error", "dead"),
    [
        (PermanentFailure(), True),
        (NotFound(), True),
        (Conflict(), False),
        (Unavailable(), False),
        (ValueError(), False),
    ],
)
def test_only_errors_that_can_pass_are_retried(
    sessions, clock, enqueue, stored, error: Exception, dead: bool
) -> None:
    sample = consumer(Recorder(error))
    enqueue(sample)
    worker_for(sessions, clock, sample).deliver_next()

    assert stored().dead is dead


def test_a_consumer_this_worker_lacks_waits_for_one_that_has_it(
    sessions, clock, enqueue, stored
) -> None:
    handler = Recorder()
    newer = consumer(handler, name="newer")
    enqueue(newer)
    older = worker_for(sessions, clock, consumer(Recorder(), name="older"))
    clock.advance(timedelta(days=30))

    assert not older.deliver_next()
    assert (stored().attempts, stored().dead) == (0, False)
    assert worker_for(sessions, clock, newer).deliver_next()
    assert len(handler.messages) == 1


def test_a_topic_this_worker_lacks_waits_for_one_that_has_it(
    sessions, clock, enqueue, stored
) -> None:
    handler, unaware = Recorder(), Recorder(PermanentFailure())
    newer = consumer(handler, topics=(TOPIC, LATER))
    enqueue(newer, topic=LATER)
    older = worker_for(sessions, clock, consumer(unaware, topics=(TOPIC,)))

    assert not older.deliver_next()
    assert (stored().attempts, stored().dead, unaware.messages) == (0, False, [])
    assert worker_for(sessions, clock, newer).deliver_next()
    assert [message.topic for message in handler.messages] == [LATER.name]


def test_a_new_message_goes_before_slow_retries(sessions, clock, enqueue) -> None:
    handler = Recorder(*[TimeoutError()] * 5)
    sample = consumer(handler)
    worker = worker_for(sessions, clock, sample)
    for number in range(5):
        enqueue(sample, n=number)
    assert drain(worker) == 5
    clock.advance(timedelta(minutes=5))
    enqueue(sample, n="new")

    assert worker.deliver_next()
    assert handler.messages[-1].payload == {"n": "new"}


def test_a_handler_can_ask_for_more_time(sessions, clock, enqueue, stored, caplog) -> None:
    answers = [RetryLater(timedelta(seconds=90)), None]
    sample = consumer(lambda message, work: answers.pop(0))
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)

    with caplog.at_level("INFO"):
        assert worker.deliver_next()
    assert [(line.levelname, line.msg, line.exc_info) for line in caplog.records] == [
        ("INFO", "outbox.postponed", None)
    ]
    assert (stored().done_at, stored().last_error) == (None, None)
    clock.advance(timedelta(seconds=89))
    assert not worker.deliver_next()
    clock.advance(timedelta(seconds=1))
    assert worker.deliver_next()
    assert stored().done_at == clock.now()


def test_waiting_for_an_answer_ends_with_the_window(sessions, clock, enqueue, stored) -> None:
    told = []
    sample = consumer(
        lambda message, work: RetryLater(timedelta(minutes=10)),
        retry=RetryPolicy(give_up_after=timedelta(hours=1)),
        on_dead=lambda message, uow: told.append(message.id),
    )
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)
    for _ in range(7):
        assert worker.deliver_next()
        clock.advance(timedelta(minutes=10))

    assert (stored().dead, stored().last_error) == (True, "StillPending")
    assert told == [stored().id]


def test_a_failed_claim_gives_its_thread_back(sessions, clock, enqueue, monkeypatch) -> None:
    sample = consumer(Recorder())
    enqueue(sample)
    share = ThreadShare({"sample": 1})
    worker = worker_for(sessions, clock, sample, share=share)
    monkeypatch.setattr(worker, "_take", lambda row, now: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        worker.deliver_next()
    monkeypatch.undo()

    assert worker.deliver_next()
    assert share.full() == set()


def test_a_death_is_reported_in_the_same_transaction(sessions, clock, enqueue, stored) -> None:
    subject = Subject("payment", uuid4())

    def on_dead(message, uow) -> None:
        uow.audit.record(AuditRecord("payment.undelivered", subject, {}))

    sample = consumer(Recorder(PermanentFailure()), on_dead=on_dead)
    enqueue(sample, subject=subject)
    worker_for(sessions, clock, sample).deliver_next()

    with sessions() as session:
        assert session.scalars(text("SELECT action FROM audit_entry")).all() == [
            "payment.undelivered"
        ]
    assert stored().dead


def test_a_failing_death_report_still_buries_the_message(sessions, clock, enqueue, stored) -> None:
    def on_dead(message, uow) -> None:
        uow.audit.record(AuditRecord("payment.undelivered", Subject("payment", uuid4()), {}))
        raise RuntimeError

    sample = consumer(Recorder(PermanentFailure()), on_dead=on_dead)
    enqueue(sample)
    worker_for(sessions, clock, sample).deliver_next()

    assert stored().dead
    with sessions() as session:
        assert session.scalar(text("SELECT count(*) FROM audit_entry")) == 0


def test_an_exhausted_budget_holds_retries_but_not_new_work(sessions, clock, enqueue) -> None:
    handler = Recorder(TimeoutError(), TimeoutError())
    sample = consumer(handler)
    worker = worker_for(sessions, clock, sample, budget=RetryBudget(per_minute=1))
    enqueue(sample, n=1)
    enqueue(sample, n=2)
    assert drain(worker) == 2
    clock.advance(timedelta(seconds=10))

    assert drain(worker) == 1
    enqueue(sample, n=3)
    assert worker.deliver_next()
    assert handler.messages[-1].payload == {"n": 3}
    clock.advance(timedelta(minutes=1))
    assert worker.deliver_next()


def test_ordered_events_of_one_transaction_keep_their_order(sessions, clock, context) -> None:
    handler = Recorder()
    ordered = consumer(handler, topics=(TOPIC, LATER), ordered=True)
    subjects = [Subject("parcel", uuid4()) for _ in range(10)]
    with Transactions(sessions, Consumers([ordered])).begin(context) as uow:
        for subject in subjects:
            uow.outbox.enqueue(LATER, {"n": 1}, subject=subject)
            uow.outbox.enqueue(TOPIC, {"n": 2}, subject=subject)

    drain(worker_for(sessions, clock, ordered))
    for subject in subjects:
        seen = [message.payload["n"] for message in handler.messages if message.subject == subject]
        assert seen == [1, 2]


def test_a_failed_event_holds_back_its_own_subject_only(sessions, clock, enqueue) -> None:
    handler = Recorder(TimeoutError())
    ordered = consumer(handler, ordered=True)
    first, second = Subject("parcel", uuid4()), Subject("parcel", uuid4())
    enqueue(ordered, subject=first, n=1)
    enqueue(ordered, subject=first, n=2)
    enqueue(ordered, subject=second, n=3)
    worker = worker_for(sessions, clock, ordered)

    drain(worker)
    assert [message.payload["n"] for message in handler.messages] == [1, 3]
    clock.advance(timedelta(seconds=2))
    drain(worker)
    assert [message.payload["n"] for message in handler.messages] == [1, 3, 1, 2]


def test_an_ordered_event_waits_while_the_earlier_one_is_being_delivered(
    sessions, clock, enqueue
) -> None:
    subject = Subject("parcel", uuid4())
    others = []

    def handle(message, work) -> None:
        others.append(worker_for(sessions, clock, ordered).deliver_next())

    ordered = consumer(handle, ordered=True)
    enqueue(ordered, subject=subject)
    enqueue(ordered, subject=subject)
    assert worker_for(sessions, clock, ordered).deliver_next()

    assert others == [False]


def test_a_dead_event_blocks_its_subject(sessions, clock, enqueue) -> None:
    handler = Recorder(PermanentFailure())
    ordered = consumer(handler, ordered=True)
    subject = Subject("parcel", uuid4())
    enqueue(ordered, subject=subject, n=1)
    enqueue(ordered, subject=subject, n=2)
    worker = worker_for(sessions, clock, ordered)

    assert drain(worker) == 1
    clock.advance(timedelta(days=2))
    assert drain(worker) == 0


def test_unordered_events_do_not_wait_for_each_other(sessions, clock, enqueue) -> None:
    handler = Recorder(TimeoutError())
    sample = consumer(handler)
    subject = Subject("parcel", uuid4())
    enqueue(sample, subject=subject, n=1)
    enqueue(sample, subject=subject, n=2)

    assert drain(worker_for(sessions, clock, sample)) == 2


def test_messages_that_fall_due_together_leave_in_the_order_written(
    sessions, clock, context
) -> None:
    handler = Recorder()
    sample = consumer(handler)
    with Transactions(sessions, Consumers([sample])).begin(context) as uow:
        for number in range(12):
            uow.outbox.enqueue(TOPIC, {"n": number})

    drain(worker_for(sessions, clock, sample))
    assert [message.payload["n"] for message in handler.messages] == list(range(12))


def test_a_lane_takes_only_its_own_messages(sessions, clock, enqueue) -> None:
    unlock, sms = Recorder(), Recorder()
    consumers = (
        consumer(unlock, name="unlock", lane=Lane.UNLOCK),
        consumer(sms, name="sms", lane=Lane.MESSAGE),
    )
    for _ in range(3):
        enqueue(*consumers)

    assert drain(worker_for(sessions, clock, *consumers, lane=Lane.UNLOCK)) == 3
    assert (len(unlock.messages), len(sms.messages)) == (3, 0)


def test_parallel_workers_share_rows_without_overlap(sessions, clock, enqueue) -> None:
    delivered: Counter[int] = Counter()
    overlapping = threading.Barrier(4)
    met = threading.local()

    def handle(message, work) -> None:
        if not getattr(met, "others", False):
            met.others = True
            overlapping.wait(20)
        delivered[message.payload["n"]] += 1

    sample = consumer(handle, timeout=timedelta(seconds=30))
    for number in range(24):
        enqueue(sample, n=number)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda _: drain(worker_for(sessions, clock, sample)), range(4)))

    assert delivered == Counter(range(24))


def test_a_worker_that_outlived_its_lease_changes_nothing(sessions, clock, enqueue, stored) -> None:
    second = Recorder()

    def slow(message, work) -> None:
        clock.advance(LEASE)
        assert worker_for(sessions, clock, consumer(second)).deliver_next()
        raise TimeoutError

    sample = consumer(slow)
    enqueue(sample)
    worker_for(sessions, clock, sample).deliver_next()

    assert [message.attempt for message in second.messages] == [2]
    assert (stored().done_at, stored().attempts, stored().last_error) == (clock.now(), 2, None)


KILLED_WORKER = """
import sys, time
from app.shared.consumers import Consumer, Consumers
from app.shared.engine import build_engine, build_sessions
from app.shared.ports import Topic
from app.shared.uow import Transactions
from devdb.clock import FrozenClock
from worker.delivery import LaneWorker

def hang(message, work):
    print("delivering", flush=True)
    time.sleep(60)

consumers = Consumers([Consumer("sample", (Topic("parcel.sample"),), hang)])
sessions = build_sessions(build_engine(sys.stdin.readline().strip()))
LaneWorker(Transactions(sessions, consumers), consumers, FrozenClock()).deliver_next()
"""


def test_a_row_someone_else_has_locked_is_passed_over(sessions, clock, enqueue) -> None:
    handler = Recorder()
    sample = consumer(handler)
    enqueue(sample, n=1)
    enqueue(sample, n=2)
    worker = worker_for(sessions, clock, sample)
    oldest = every(sessions)[0].id
    with sessions.begin() as operator:
        operator.execute(
            text("SELECT 1 FROM outbox WHERE id = :id FOR UPDATE"), {"id": oldest}
        ).one()
        assert worker.deliver_next()
        assert not worker.deliver_next()

    assert [message.payload["n"] for message in handler.messages] == [2]
    assert worker.deliver_next()


def test_a_delivery_that_could_not_be_recorded_is_repeated_with_the_same_id(
    sessions, clock, enqueue, monkeypatch
) -> None:
    handler = Recorder()
    sample = consumer(handler)
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)

    def lost(*_: object, **__: object) -> None:
        raise ConnectionError

    with monkeypatch.context() as broken:
        broken.setattr(worker, "_settle", lost)
        with pytest.raises(ConnectionError):
            worker.deliver_next()
    clock.advance(LEASE)
    assert worker.deliver_next()

    assert len(handler.messages) == 2
    assert len({message.id for message in handler.messages}) == 1


def kill_mid_delivery(url: str) -> None:
    process = subprocess.Popen(  # noqa: S603
        [sys.executable, "-c", KILLED_WORKER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    give_up = threading.Timer(60, process.kill)
    give_up.start()
    try:
        process.stdin.write(f"{url}\n")
        process.stdin.flush()
        assert process.stdout.readline() == "delivering\n"
    finally:
        give_up.cancel()
        process.send_signal(signal.SIGKILL)
        process.communicate(timeout=10)


def test_a_worker_killed_mid_delivery_redelivers(
    sessions, clock, enqueue, stored, database
) -> None:
    handler = Recorder()
    sample = consumer(handler)
    enqueue(sample)
    kill_mid_delivery(database.app_url)
    worker = worker_for(sessions, clock, sample)

    assert (stored().attempts, stored().done_at) == (1, None)
    assert not worker.deliver_next()
    clock.advance(LEASE)
    assert worker.deliver_next()
    assert [message.attempt for message in handler.messages] == [2]
    assert stored().done_at == clock.now()


class Killed(BaseException):
    pass


def test_a_message_that_keeps_killing_workers_is_buried(sessions, clock, enqueue, stored) -> None:
    def die(message, work) -> None:
        raise Killed

    sample = consumer(die, retry=RetryPolicy(give_up_after=None))
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)
    for _ in range(MAX_LOST_CLAIMS):
        with pytest.raises(Killed):
            worker.deliver_next()
        clock.advance(LEASE)

    assert worker.deliver_next()
    assert (stored().dead, stored().last_error) == (True, "LeaseExpired")


def test_lost_claims_are_forgotten_after_an_ordinary_failure(
    sessions, clock, enqueue, stored
) -> None:
    ends = [Killed(), Killed(), TimeoutError()]

    def handle(message, work) -> None:
        raise ends.pop(0)

    sample = consumer(handle, retry=STEADY)
    enqueue(sample)
    worker = worker_for(sessions, clock, sample)
    for _ in range(2):
        with pytest.raises(Killed):
            worker.deliver_next()
        clock.advance(LEASE)
    assert worker.deliver_next()

    assert (stored().attempts, stored().lost_claims) == (3, 0)


def test_a_timeout_too_long_for_the_lease_is_refused() -> None:
    with pytest.raises(ValueError, match="lease"):
        consumer(Recorder(), timeout=timedelta(seconds=31))


def test_two_consumers_cannot_share_a_name() -> None:
    with pytest.raises(ValueError, match="two consumers"):
        Consumers([consumer(Recorder()), consumer(Recorder())])
