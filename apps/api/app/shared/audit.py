from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Index, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import APPEND_ONLY, Base, Created, Identified
from app.shared.ports import AuditRecord
from app.shared.request_context import RequestContext


class AuditEntryRow(Identified, Created, Base):
    __tablename__ = "audit_entry"
    __table_args__ = (
        Index(None, "subject_kind", "subject_id", "occurred_at"),
        {"info": {APPEND_ONLY: True}},
    )

    actor_user_id: Mapped[UUID | None]
    organisation_id: Mapped[UUID | None]
    request_id: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    subject_kind: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[UUID]
    schema_version: Mapped[int]
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    occurred_at: Mapped[datetime]


class SqlAuditTrail:
    def __init__(self, session: Session, context: RequestContext) -> None:
        self._session = session
        self._context = context

    def record(self, entry: AuditRecord) -> None:
        now = self._context.now()
        self._session.add(
            AuditEntryRow(
                actor_user_id=self._context.actor.user_id,
                organisation_id=self._context.actor.organisation_id,
                request_id=self._context.request_id,
                action=entry.action,
                subject_kind=entry.subject_kind,
                subject_id=entry.subject_id,
                schema_version=entry.schema_version,
                snapshot=dict(entry.snapshot),
                occurred_at=now,
                created_at=now,
            )
        )
