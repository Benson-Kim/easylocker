import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Index, LargeBinary, Text, UniqueConstraint, delete, select
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import Base, Identified, Updated
from app.shared.errors import IdempotencyKeyReused
from app.shared.request_context import Actor

RETENTION = timedelta(days=30)


class IdempotencyRow(Identified, Updated, Base):
    __tablename__ = "idempotency_record"
    __table_args__ = (UniqueConstraint("key", "scope"), Index(None, "expires_at"))

    key: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(Text)
    request_hash: Mapped[bytes] = mapped_column(LargeBinary)
    response: Mapped[dict[str, Any]] = mapped_column(JSONB)
    expires_at: Mapped[datetime]


@dataclass(frozen=True)
class WriteRequest:
    key: str
    scope: str
    request_hash: bytes


@dataclass(frozen=True)
class StoredResponse:
    status_code: int
    body: Any
    replayed: bool = False


def scope_of(actor: Actor) -> str:
    return f"{actor.organisation_id}:{actor.user_id}"


def hash_request(method: str, path: str, query: str, body: Any) -> bytes:
    canonical = json.dumps([method, path, query, body], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).digest()


def run_once(
    session: Session, request: WriteRequest, now: datetime, work: Callable[[], StoredResponse]
) -> StoredResponse:
    """Run work and store its response in the caller's transaction.

    A concurrent request with the same key waits on the unique index until the first one commits,
    then replays its response, or runs if the first one rolled back.
    """
    row = _claim(session, request, now)
    if row is None:
        row = session.scalars(
            select(IdempotencyRow)
            .where(IdempotencyRow.key == request.key, IdempotencyRow.scope == request.scope)
            .with_for_update()
        ).one()
        if row.expires_at > now:
            if row.request_hash != request.request_hash:
                raise IdempotencyKeyReused
            return StoredResponse(row.response["status_code"], row.response["body"], replayed=True)
        row.request_hash = request.request_hash
    response = work()
    row.response = {"status_code": response.status_code, "body": response.body}
    row.expires_at = now + RETENTION
    row.updated_at = now
    return response


def _claim(session: Session, request: WriteRequest, now: datetime) -> IdempotencyRow | None:
    return session.scalars(
        insert(IdempotencyRow)
        .values(
            key=request.key,
            scope=request.scope,
            request_hash=request.request_hash,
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
