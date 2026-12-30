import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from hmac import compare_digest
from typing import Any

from sqlalchemy import Index, LargeBinary, Text, UniqueConstraint, delete, select
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import Base, Identified, Updated
from app.shared.errors import Conflict, IdempotencyKeyReused
from app.shared.request_context import Actor
from app.shared.request_hash import RequestHasher
from app.shared.sensitive import refuse_sensitive

RETENTION = timedelta(days=30)
GIVEN_UP = {
    "status_code": 409,
    "refusal": "given_up",
    "message": "Whoever sent this was told that it did not arrive.",
}


class IdempotencyRow(Identified, Updated, Base):
    __tablename__ = "idempotency_record"
    __table_args__ = (UniqueConstraint("key", "scope"), Index(None, "expires_at"))

    key: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(Text)
    request_hash: Mapped[bytes] = mapped_column(LargeBinary)
    request_hash_key_version: Mapped[int]
    response: Mapped[dict[str, Any]] = mapped_column(JSONB)
    expires_at: Mapped[datetime]


@dataclass(frozen=True)
class WriteRequest:
    key: str
    scope: str
    content: bytes = field(repr=False)
    hasher: RequestHasher

    def hash(self, version: int) -> bytes | None:
        """Bound to the key and scope too, so equal bodies do not look equal in the database."""
        message = b"\0".join([self.scope.encode(), self.key.encode(), self.content])
        return self.hasher.sign(message, version)

    def current_hash(self) -> bytes:
        signed = self.hash(self.hasher.current)
        if signed is None:
            raise RuntimeError("the current key is always present")
        return signed


@dataclass(frozen=True)
class Outcome:
    record: Mapping[str, Any]
    replayed: bool


def person_scope(actor: Actor) -> str:
    return f"{actor.kind.value}:{actor.organisation_id}:{actor.id}"


def public_scope(route: str) -> str:
    return f"public:{route}"


def canonical_request(method: str, path: str, query: str, body: Any) -> bytes:
    return json.dumps([method, path, query, body], sort_keys=True, separators=(",", ":")).encode()


def run_once(
    session: Session,
    request: WriteRequest,
    now: datetime,
    work: Callable[[], Mapping[str, Any]],
    *,
    expiry: Callable[[Mapping[str, Any], datetime], datetime] = lambda _, now: now + RETENTION,
) -> Outcome:
    """Run work and store the record it returns, in the caller's transaction.

    A concurrent request with the same key waits on the unique index until the first one commits,
    then gets its record, or runs if the first one rolled back.
    """
    row = _claim(session, request, now)
    if row is None:
        row = session.scalars(
            select(IdempotencyRow)
            .where(IdempotencyRow.key == request.key, IdempotencyRow.scope == request.scope)
            .with_for_update()
        ).one()
        if row.expires_at > now:
            _ensure_same_request(row, request)
            return Outcome(row.response, replayed=True)
        row.request_hash = request.current_hash()
        row.request_hash_key_version = request.hasher.current
    record = work()
    refuse_sensitive(record, "the stored response")
    row.response = dict(record)
    row.expires_at = expiry(record, now)
    row.updated_at = now
    return Outcome(record, replayed=False)


def give_up(session: Session, request: WriteRequest, now: datetime) -> bool:
    """For a write whose answer was lost. True when it was done. Otherwise its key is taken now, so
    that it is refused however late it arrives, and the same may be sent under another key. One
    that is still running is waited for."""
    row = _claim(session, request, now)
    if row is None:
        row = session.scalars(
            select(IdempotencyRow)
            .where(IdempotencyRow.key == request.key, IdempotencyRow.scope == request.scope)
            .with_for_update()
        ).one()
        if row.expires_at > now and "refusal" not in row.response:
            return True
        row.request_hash = request.current_hash()
        row.request_hash_key_version = request.hasher.current
    row.response = GIVEN_UP
    row.expires_at = now + RETENTION
    row.updated_at = now
    return False


def _ensure_same_request(row: IdempotencyRow, request: WriteRequest) -> None:
    expected = request.hash(row.request_hash_key_version)
    if expected is None:
        raise Conflict(
            "This request was already handled, but its response can no longer be shown.",
            code="response_not_kept",
        )
    if not compare_digest(expected, row.request_hash):
        raise IdempotencyKeyReused


def _claim(session: Session, request: WriteRequest, now: datetime) -> IdempotencyRow | None:
    return session.scalars(
        insert(IdempotencyRow)
        .values(
            key=request.key,
            scope=request.scope,
            request_hash=request.current_hash(),
            request_hash_key_version=request.hasher.current,
            response={},
            expires_at=now + RETENTION,
            created_at=now,
            updated_at=now,
        )
        .on_conflict_do_nothing(index_elements=["key", "scope"])
        .returning(IdempotencyRow)
    ).one_or_none()


def purge_expired(session: Session, now: datetime, limit: int = 1000) -> int:
    expired = (
        select(IdempotencyRow.id)
        .where(IdempotencyRow.expires_at <= now)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    removed = session.scalars(
        delete(IdempotencyRow)
        .where(IdempotencyRow.id.in_(expired))
        .returning(IdempotencyRow.id)
        .execution_options(synchronize_session=False)
    )
    return len(removed.all())
