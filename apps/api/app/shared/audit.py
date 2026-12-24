from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Index, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import APPEND_ONLY, Base, Created, Identified, one_of
from app.shared.ports import AuditRecord
from app.shared.request_context import ActorKind, RequestContext
from app.shared.sensitive import refuse_sensitive


class AuditEntryRow(Identified, Created, Base):
    __tablename__ = "audit_entry"
    __table_args__ = (
        one_of("actor_kind", *(kind.value for kind in ActorKind), name="actor_kind"),
        Index(None, "subject_kind", "subject_id", "occurred_at"),
        Index(None, "organisation_id", "occurred_at"),
        Index(None, "request_id"),
        {"info": {APPEND_ONLY: True}},
    )

    actor_kind: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[UUID | None]
    on_behalf_of: Mapped[UUID | None]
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
        refuse_sensitive(entry.snapshot, f"the audit snapshot of {entry.action}")
        now = self._context.now()
        actor = self._context.actor
        self._session.add(
            AuditEntryRow(
                actor_kind=actor.kind.value,
                actor_id=actor.id,
                on_behalf_of=actor.on_behalf_of,
                organisation_id=actor.organisation_id,
                request_id=self._context.request_id,
                action=entry.action,
                subject_kind=entry.subject.kind,
                subject_id=entry.subject.id,
                schema_version=entry.schema_version,
                snapshot=dict(entry.snapshot),
                occurred_at=now,
                created_at=now,
            )
        )
