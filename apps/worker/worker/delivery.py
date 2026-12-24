import logging
import threading
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import and_, exists, or_, select, update
from sqlalchemy.orm import Session, aliased

from app.shared.clock import Clock
from app.shared.consumers import LEASE, Consumer, Consumers, Lane, Message, PermanentFailure, Work
from app.shared.errors import AppError, Conflict, Unavailable
from app.shared.logs import log_event, request_id_in_scope
from app.shared.outbox import OutboxRow
from app.shared.ports import Subject
from app.shared.request_context import Actor, ActorKind, RequestContext
from app.shared.uow import Transactions
from worker.retry import RetryBudget

logger = logging.getLogger("worker.outbox")

MAX_LOST_CLAIMS = 5
IDLE_WAIT = timedelta(seconds=1)
LONGEST_WAIT_AFTER_FAILURES = timedelta(seconds=10)


@dataclass(frozen=True)
class Claim:
    id: UUID
    message: Message
    consumer: Consumer
    lost_claims: int
    age: timedelta


@dataclass(frozen=True)
class Running:
    """What a thread is delivering now, for the watchdog. started is a monotonic time."""

    message_id: UUID
    consumer: Consumer
    started: float


class LaneWorker:
    """Delivers one lane's messages, one at a time. A lane may have several of these."""

    def __init__(
        self,
        transactions: Transactions,
        consumers: Consumers,
        clock: Clock,
        *,
        lane: Lane = Lane.DEFAULT,
        budget: RetryBudget | None = None,
        idle_wait: timedelta = IDLE_WAIT,
    ) -> None:
        self._transactions = transactions
        self._consumers = consumers
        self._clock = clock
        self._lane = lane
        self._budget = budget or RetryBudget()
        self._idle_wait = idle_wait
        self.running: Running | None = None

    def run(self, stop: threading.Event) -> None:
        failures = 0
        while not stop.is_set():
            try:
                busy = self.deliver_next()
                failures = 0
            except Exception as error:
                log_event(
                    logger,
                    logging.ERROR,
                    "worker.loop_failed",
                    failure=error,
                    lane=self._lane.value,
                )
                busy = False
                failures += 1
            if not busy:
                stop.wait(self._wait_after(failures).total_seconds())

    def _wait_after(self, failures: int) -> timedelta:
        wait: timedelta = self._idle_wait * 2 ** min(failures, 10)
        return min(wait, LONGEST_WAIT_AFTER_FAILURES)

    def deliver_next(self) -> bool:
        claim = self._claim()
        if claim is None:
            return False
        token = request_id_in_scope.set(claim.message.request_id)
        self.running = Running(claim.message.id, claim.consumer, time.monotonic())
        try:
            self._deliver(claim)
        finally:
            self.running = None
            request_id_in_scope.reset(token)
        return True

    def _claim(self) -> Claim | None:
        """Only consumers this release knows are claimed. Messages for others wait for a worker
        that has them."""
        now = self._clock.now()
        due = select(OutboxRow).where(
            OutboxRow.lane == self._lane.value,
            OutboxRow.consumer.in_(self._consumers.names()),
            OutboxRow.done_at.is_(None),
            ~OutboxRow.dead,
            OutboxRow.available_at <= now,
            or_(OutboxRow.claimed_until.is_(None), OutboxRow.claimed_until <= now),
            self._is_next_for_its_subject(),
        )
        if not self._budget.allows_retry(now):
            due = due.where(OutboxRow.attempts == 0)
        with self._transactions.sessions.begin() as session:
            row = session.scalars(
                due.order_by(OutboxRow.available_at, OutboxRow.position)
                .limit(1)
                .with_for_update(skip_locked=True)
            ).one_or_none()
            if row is None:
                return None
            if row.attempts > 0:
                self._budget.spend()
            if row.claimed_until is not None:
                row.lost_claims += 1
            row.attempts += 1
            row.claim_id = uuid4()
            row.claimed_until = now + LEASE
            row.updated_at = now
            return Claim(
                id=row.claim_id,
                message=_message(row),
                consumer=self._consumers.named(row.consumer),
                lost_claims=row.lost_claims,
                age=now - row.due_since,
            )

    def _is_next_for_its_subject(self) -> Any:
        earlier = aliased(OutboxRow)
        return or_(
            OutboxRow.consumer.not_in(self._consumers.ordered_names()),
            ~exists().where(
                and_(
                    earlier.consumer == OutboxRow.consumer,
                    earlier.subject_kind == OutboxRow.subject_kind,
                    earlier.subject_id == OutboxRow.subject_id,
                    earlier.position < OutboxRow.position,
                    earlier.done_at.is_(None),
                )
            ),
        )

    def _context(self, claim: Claim) -> RequestContext:
        actor = Actor.system(claim.message.actor.organisation_id)
        return RequestContext(actor, claim.message.request_id, self._clock)

    def _deliver(self, claim: Claim) -> None:
        if claim.lost_claims >= MAX_LOST_CLAIMS:
            self._bury(claim, "LeaseExpired")
            return
        deadline = self._clock.now() + claim.consumer.timeout
        work = Work(self._transactions, self._context(claim), deadline)
        try:
            claim.consumer.handle(claim.message, work)
        except Exception as error:
            self._fail(claim, error)
        else:
            if self._settle(claim, done_at=self._clock.now(), last_error=None):
                self._log(logging.INFO, "outbox.delivered", claim)

    def _fail(self, claim: Claim, error: Exception) -> None:
        reason = type(error).__name__
        retry = claim.consumer.retry
        if _is_permanent(error) or retry.exhausted(claim.message.attempt, claim.age):
            self._bury(claim, reason, error)
            return
        delay = retry.delay(claim.message.attempt)
        next_try = self._clock.now() + delay
        if self._settle(claim, available_at=next_try, last_error=reason, lost_claims=0):
            self._log(
                logging.WARNING,
                "outbox.retry_scheduled",
                claim,
                failure=error,
                delay_seconds=round(delay.total_seconds(), 1),
            )

    def _bury(self, claim: Claim, reason: str, error: Exception | None = None) -> None:
        changes = {"dead": True, "last_error": reason}
        on_dead = claim.consumer.on_dead
        try:
            with self._transactions.begin(self._context(claim)) as uow:
                buried = self._release(uow.session, claim, **changes)
                if buried and on_dead is not None:
                    on_dead(claim.message, uow)
        except Exception as failure:
            if on_dead is None:
                raise
            self._log(logging.ERROR, "outbox.on_dead_failed", claim, failure=failure)
            buried = self._settle(claim, **changes)
        if buried:
            self._log(logging.ERROR, "outbox.dead_lettered", claim, failure=error, reason=reason)

    def _settle(self, claim: Claim, **changes: Any) -> bool:
        with self._transactions.sessions.begin() as session:
            return self._release(session, claim, **changes)

    def _release(self, session: Session, claim: Claim, **changes: Any) -> bool:
        """Only the current claim may settle a row. A worker that outlived its lease changes
        nothing, because the newer claim has another id."""
        settled = session.execute(
            update(OutboxRow)
            .where(OutboxRow.id == claim.message.id, OutboxRow.claim_id == claim.id)
            .values(claimed_until=None, claim_id=None, updated_at=self._clock.now(), **changes)
            .returning(OutboxRow.id)
            .execution_options(synchronize_session=False)
        ).first()
        if settled is None:
            self._log(logging.WARNING, "outbox.claim_lost", claim)
        return settled is not None

    def _log(
        self,
        level: int,
        event: str,
        claim: Claim,
        *,
        failure: Exception | None = None,
        **fields: Any,
    ) -> None:
        log_event(
            logger,
            level,
            event,
            failure=failure,
            outbox_id=str(claim.message.id),
            topic=claim.message.topic,
            consumer=claim.consumer.name,
            attempt=claim.message.attempt,
            **fields,
        )


def _is_permanent(error: Exception) -> bool:
    if isinstance(error, AppError):
        return not isinstance(error, Conflict | Unavailable)
    return isinstance(error, PermanentFailure)


def _message(row: OutboxRow) -> Message:
    subject = (
        Subject(row.subject_kind, row.subject_id) if row.subject_kind and row.subject_id else None
    )
    return Message(
        id=row.id,
        topic=row.topic,
        payload=row.payload,
        subject=subject,
        actor=Actor(ActorKind(row.actor_kind), row.actor_id, row.organisation_id),
        request_id=row.request_id,
        attempt=row.attempts,
    )
