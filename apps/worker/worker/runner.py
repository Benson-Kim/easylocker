import logging
import os
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import timedelta
from typing import Any
from uuid import UUID

from app.shared.clock import Clock
from app.shared.consumers import LEASE, Consumers, Lane
from app.shared.logs import log_event
from app.shared.uow import Transactions
from worker.delivery import LaneWorker
from worker.housekeeping import Housekeeping
from worker.retry import RetryBudget

logger = logging.getLogger("worker.runner")

THREADS: Mapping[Lane, int] = {
    Lane.UNLOCK: 2,
    Lane.PAYMENT: 2,
    Lane.MESSAGE: 4,
    Lane.BULK: 1,
    Lane.DEFAULT: 2,
}
STUCK_AFTER = LEASE - timedelta(seconds=10)
DRAIN_FOR = timedelta(seconds=35)
EXIT_STUCK = 70


def connections_for(lanes: Sequence[Lane]) -> int:
    return sum(THREADS[lane] for lane in lanes) + 1


class Runner:
    """Runs each lane on its own threads with its own retry budget.

    A handler that runs past its timeout is reported. One that is still running shortly before
    its lease ends takes the process down, so no second worker overlaps it.
    """

    def __init__(
        self,
        transactions: Transactions,
        consumers: Consumers,
        clock: Clock,
        *,
        lanes: Sequence[Lane] = tuple(Lane),
        stuck_after: timedelta = STUCK_AFTER,
        abort: Callable[[int], object] = os._exit,
    ) -> None:
        self._lanes = lanes
        self._stuck_after = stuck_after.total_seconds()
        self._abort = abort
        self._reported: set[tuple[UUID, float]] = set()
        self._housekeeping = Housekeeping(transactions, clock)
        self._workers = [
            LaneWorker(transactions, consumers, clock, lane=lane, budget=budget)
            for lane in lanes
            for budget in [RetryBudget()]
            for _ in range(THREADS[lane])
        ]

    def run(self, stop: threading.Event, *, watch_every: float = 1.0) -> None:
        targets = [worker.run for worker in self._workers] + [self._housekeeping.run]
        threads = [threading.Thread(target=target, args=(stop,), daemon=True) for target in targets]
        for thread in threads:
            thread.start()
        log_event(
            logger, logging.INFO, "worker.started", lanes=[lane.value for lane in self._lanes]
        )
        while not stop.wait(watch_every):
            self.watch(threads)
        drained_by = time.monotonic() + DRAIN_FOR.total_seconds()
        for thread in threads:
            thread.join(max(0.0, drained_by - time.monotonic()))
        log_event(logger, logging.INFO, "worker.stopped")

    def watch(self, threads: Sequence[threading.Thread] = ()) -> None:
        now = time.monotonic()
        for worker in self._workers:
            running = worker.running
            if running is None:
                continue
            elapsed = now - running.started
            facts: dict[str, Any] = {
                "outbox_id": str(running.message_id),
                "consumer": running.consumer.name,
                "seconds": round(elapsed, 1),
            }
            if elapsed >= self._stuck_after:
                log_event(logger, logging.CRITICAL, "worker.handler_stuck", **facts)
                self._abort(EXIT_STUCK)
                return
            seen = (running.message_id, running.started)
            if elapsed > running.consumer.timeout.total_seconds() and seen not in self._reported:
                self._reported.add(seen)
                log_event(logger, logging.ERROR, "worker.handler_overran", **facts)
        if any(not thread.is_alive() for thread in threads):
            log_event(logger, logging.CRITICAL, "worker.thread_died")
            self._abort(EXIT_STUCK)
