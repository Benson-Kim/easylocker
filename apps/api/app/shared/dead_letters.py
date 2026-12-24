from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.shared.errors import Conflict, NotFound
from app.shared.outbox import OutboxRow
from app.shared.ports import AuditRecord, Subject
from app.shared.uow import UnitOfWork

MAX_LISTED = 200


@dataclass(frozen=True)
class DeadLetter:
    id: UUID
    consumer: str
    topic: str
    subject: Subject | None
    request_id: str
    attempts: int
    last_error: str | None
    created_at: datetime


class DeadLetters:
    """Messages that ran out of retries. Requeueing and skipping are audited."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def listing(self, *, consumer: str | None = None, limit: int = 50) -> Sequence[DeadLetter]:
        statement = select(OutboxRow).where(OutboxRow.dead, OutboxRow.done_at.is_(None))
        if consumer is not None:
            statement = statement.where(OutboxRow.consumer == consumer)
        ordered = statement.order_by(OutboxRow.position).limit(max(1, min(limit, MAX_LISTED)))
        return [_letter(row) for row in self._uow.session.scalars(ordered)]

    def requeue(self, message_id: UUID, *, operator: str, reason: str) -> None:
        row = self._locked(message_id)
        now = self._uow.context.now()
        self._record("outbox.requeued", row, operator, reason)
        row.dead = False
        row.window_attempts = 0
        row.lost_claims = 0
        row.available_at = now
        row.due_since = now
        row.updated_at = now

    def skip(self, message_id: UUID, *, operator: str, reason: str) -> None:
        row = self._locked(message_id)
        now = self._uow.context.now()
        self._record("outbox.skipped", row, operator, reason)
        row.done_at = now
        row.updated_at = now

    def _locked(self, message_id: UUID) -> OutboxRow:
        row = self._uow.session.scalars(
            select(OutboxRow).where(OutboxRow.id == message_id).with_for_update()
        ).one_or_none()
        if row is None:
            raise NotFound("No message has this id.")
        if not row.dead or row.done_at is not None:
            raise Conflict("This message is not a dead letter.", code="not_dead")
        return row

    def _record(self, action: str, row: OutboxRow, operator: str, reason: str) -> None:
        snapshot = {
            "consumer": row.consumer,
            "topic": row.topic,
            "attempts": row.attempts,
            "last_error": row.last_error,
            "operator": operator,
            "reason": reason,
        }
        self._uow.audit.record(AuditRecord(action, Subject("outbox", row.id), snapshot))


def _letter(row: OutboxRow) -> DeadLetter:
    subject = (
        Subject(row.subject_kind, row.subject_id) if row.subject_kind and row.subject_id else None
    )
    return DeadLetter(
        id=row.id,
        consumer=row.consumer,
        topic=row.topic,
        subject=subject,
        request_id=row.request_id,
        attempts=row.attempts,
        last_error=row.last_error,
        created_at=row.created_at,
    )
