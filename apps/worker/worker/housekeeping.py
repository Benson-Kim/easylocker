import logging
import threading
from collections.abc import Callable, Sequence
from datetime import timedelta

from sqlalchemy import func, select, tuple_

from app.shared.clock import Clock
from app.shared.consumers import Consumers
from app.shared.idempotency import purge_expired
from app.shared.jobs import Job
from app.shared.logs import log_event
from app.shared.outbox import OutboxRow
from app.shared.uow import Transactions

logger = logging.getLogger("worker.housekeeping")

PURGE_EVERY = timedelta(hours=1)
PURGE_BATCH = 1000
COUNT_EVERY = timedelta(minutes=1)
MOST_COUNTED = 20


class Housekeeping:
    def __init__(
        self,
        transactions: Transactions,
        consumers: Consumers,
        clock: Clock,
        *,
        batch: int = PURGE_BATCH,
        jobs: Sequence[Job] = (),
    ) -> None:
        self._transactions = transactions
        self._consumers = consumers
        self._clock = clock
        self._batch = batch
        self._jobs = jobs

    def run(self, stop: threading.Event) -> None:
        """Counts and runs the jobs every minute and purges every hour, starting at once."""
        rounds = 0
        while not stop.is_set():
            self._attempt(self.count_unknown)
            self.run_jobs()
            if rounds % (PURGE_EVERY // COUNT_EVERY) == 0:
                self._attempt(lambda: self.purge(stop))
            rounds += 1
            stop.wait(COUNT_EVERY.total_seconds())

    def run_jobs(self) -> None:
        """A job that fails is reported and tried again a minute later. The others still run."""
        for job in self._jobs:
            try:
                changed = job.run(self._transactions, self._clock)
            except Exception as error:
                log_event(logger, logging.ERROR, "job.failed", job=job.name, failure=error)
            else:
                log_event(logger, logging.INFO, "job.done", job=job.name, rows=changed)

    def _attempt(self, job: Callable[[], object]) -> None:
        try:
            job()
        except Exception as error:
            log_event(logger, logging.ERROR, "housekeeping.failed", failure=error)

    def count_unknown(self) -> int:
        """Reports messages for a consumer or topic this release does not have. During a rollout
        a newer worker takes them. Afterwards they mean a consumer was renamed or removed."""
        waiting = func.count()
        statement = (
            select(OutboxRow.consumer, OutboxRow.topic, waiting)
            .where(
                OutboxRow.done_at.is_(None),
                ~OutboxRow.dead,
                tuple_(OutboxRow.consumer, OutboxRow.topic).not_in(self._consumers.pairs()),
            )
            .group_by(OutboxRow.consumer, OutboxRow.topic)
            .order_by(waiting.desc())
            .limit(MOST_COUNTED)
        )
        with self._transactions.sessions() as session:
            found = session.execute(statement).all()
        for consumer, topic, rows in found:
            log_event(
                logger,
                logging.WARNING,
                "outbox.unknown_waiting",
                consumer=consumer,
                topic=topic,
                rows=rows,
            )
        return sum(rows for _, _, rows in found)

    def purge(self, stop: threading.Event | None = None) -> int:
        """Removes every expired idempotency record, one short transaction for each batch."""
        total = 0
        while stop is None or not stop.is_set():
            with self._transactions.sessions.begin() as session:
                removed = purge_expired(session, self._clock.now(), self._batch)
            total += removed
            if removed < self._batch:
                break
        log_event(logger, logging.INFO, "idempotency.purged", rows=total)
        return total
