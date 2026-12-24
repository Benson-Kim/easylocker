import logging
import threading
from datetime import timedelta

from app.shared.clock import Clock
from app.shared.idempotency import purge_expired
from app.shared.logs import log_event
from app.shared.uow import Transactions

logger = logging.getLogger("worker.housekeeping")

PURGE_EVERY = timedelta(hours=1)
PURGE_BATCH = 1000


class Housekeeping:
    def __init__(
        self, transactions: Transactions, clock: Clock, *, batch: int = PURGE_BATCH
    ) -> None:
        self._transactions = transactions
        self._clock = clock
        self._batch = batch

    def run(self, stop: threading.Event) -> None:
        while not stop.is_set():
            try:
                self.purge(stop)
            except Exception as error:
                log_event(logger, logging.ERROR, "housekeeping.failed", failure=error)
            stop.wait(PURGE_EVERY.total_seconds())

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
