import logging
import threading
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.shared.clock import Clock
from app.shared.idempotency import purge_expired
from app.shared.logs import log_event, request_id_in_scope
from app.shared.outbox import OutboxRow
from worker.retry import RetryBudget, RetryPolicy

logger = logging.getLogger("worker.outbox")


@dataclass(frozen=True)
class Message:
    """Delivered at least once. Handlers pass id to the provider as the deduplication key."""

    id: UUID
    topic: str
    payload: Mapping[str, Any]
    request_id: str
    attempt: int


class Handler(Protocol):
    def __call__(self, message: Message, timeout: timedelta) -> None: ...


class PermanentFailure(Exception):
    """Trying again cannot help."""


class NoHandler(Exception):
    pass


@dataclass(frozen=True)
class Timing:
    lease: timedelta = timedelta(seconds=60)
    handler_timeout: timedelta = timedelta(seconds=10)
    idle_wait: timedelta = timedelta(seconds=1)
    purge_every: timedelta = timedelta(hours=1)

    def __post_init__(self) -> None:
        if self.handler_timeout * 2 > self.lease:
            raise ValueError("the lease must be at least twice the handler timeout")


class OutboxWorker:
    def __init__(
        self,
        sessions: sessionmaker[Session],
        handlers: Mapping[str, Handler],
        clock: Clock,
        *,
        policy: RetryPolicy | None = None,
        budget: RetryBudget | None = None,
        timing: Timing | None = None,
    ) -> None:
        self._sessions = sessions
        self._handlers = handlers
        self._clock = clock
        self._policy = policy or RetryPolicy()
        self._budget = budget or RetryBudget()
        self._timing = timing or Timing()
        self._purge_due: datetime | None = None

    def run(self, stop: threading.Event) -> None:
        log_event(logger, logging.INFO, "worker.started", topics=sorted(self._handlers))
        while not stop.is_set():
            try:
                busy = self.deliver_next()
                self._purge_when_due()
            except SQLAlchemyError as error:
                log_event(logger, logging.ERROR, "worker.database_failed", failure=error)
                busy = False
            if not busy:
                stop.wait(self._timing.idle_wait.total_seconds())
        log_event(logger, logging.INFO, "worker.stopped")

    def deliver_next(self) -> bool:
        message = self._claim()
        if message is None:
            return False
        token = request_id_in_scope.set(message.request_id)
        try:
            self._deliver(message)
        finally:
            request_id_in_scope.reset(token)
        return True

    def _claim(self) -> Message | None:
        now = self._clock.now()
        due = select(OutboxRow).where(
            OutboxRow.done_at.is_(None),
            ~OutboxRow.dead,
            OutboxRow.available_at <= now,
            or_(OutboxRow.claimed_until.is_(None), OutboxRow.claimed_until <= now),
        )
        if not self._budget.allows_retry(now):
            due = due.where(OutboxRow.attempts == 0)
        with self._sessions.begin() as session:
            row = session.scalars(
                due.order_by(OutboxRow.available_at, OutboxRow.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            ).one_or_none()
            if row is None:
                return None
            if row.attempts > 0:
                self._budget.spend()
            row.attempts += 1
            row.claimed_until = now + self._timing.lease
            row.updated_at = now
            return Message(row.id, row.topic, row.payload, row.request_id, row.attempts)

    def _deliver(self, message: Message) -> None:
        if message.attempt > self._policy.max_attempts:
            self._bury(message, "LeaseExpired")
            return
        handler = self._handlers.get(message.topic)
        try:
            if handler is None:
                raise NoHandler(message.topic)
            handler(message, self._timing.handler_timeout)
        except Exception as error:
            self._fail(message, error)
        else:
            self._settle(message, done_at=self._clock.now(), last_error=None)
            self._log(logging.INFO, "outbox.delivered", message)

    def _fail(self, message: Message, error: Exception) -> None:
        reason = type(error).__name__
        if isinstance(error, PermanentFailure) or self._policy.exhausted(message.attempt):
            self._bury(message, reason, error)
            return
        delay = self._policy.delay(message.attempt)
        self._settle(message, available_at=self._clock.now() + delay, last_error=reason)
        self._log(
            logging.WARNING,
            "outbox.retry_scheduled",
            message,
            failure=error,
            delay_seconds=round(delay.total_seconds(), 1),
        )

    def _bury(self, message: Message, reason: str, error: Exception | None = None) -> None:
        self._settle(message, dead=True, last_error=reason)
        self._log(logging.ERROR, "outbox.dead_lettered", message, failure=error, reason=reason)

    def _settle(self, message: Message, **changes: Any) -> None:
        """Only the current claim may settle a row. A worker that outlived its lease changes
        nothing, because the newer claim raised the attempt number."""
        with self._sessions.begin() as session:
            settled = session.execute(
                update(OutboxRow)
                .where(OutboxRow.id == message.id, OutboxRow.attempts == message.attempt)
                .values(claimed_until=None, updated_at=self._clock.now(), **changes)
                .returning(OutboxRow.id)
            ).first()
        if settled is None:
            self._log(logging.WARNING, "outbox.claim_lost", message)

    def _log(
        self,
        level: int,
        event: str,
        message: Message,
        *,
        failure: Exception | None = None,
        **fields: Any,
    ) -> None:
        log_event(
            logger,
            level,
            event,
            failure=failure,
            outbox_id=message.id,
            topic=message.topic,
            attempt=message.attempt,
            **fields,
        )

    def _purge_when_due(self) -> None:
        now = self._clock.now()
        if self._purge_due is not None and now < self._purge_due:
            return
        with self._sessions.begin() as session:
            removed = purge_expired(session, now)
        self._purge_due = now + self._timing.purge_every
        log_event(logger, logging.INFO, "idempotency.purged", rows=removed)
