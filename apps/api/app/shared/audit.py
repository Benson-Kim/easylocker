from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Index, Text, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import APPEND_ONLY, Base, Created, Identified, one_of
from app.shared.ports import AuditRecord, Subject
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
    actor_role: Mapped[str | None] = mapped_column(Text)
    provider_name: Mapped[str | None] = mapped_column(Text)
    on_behalf_of: Mapped[UUID | None]
    organisation_id: Mapped[UUID | None]
    request_id: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    subject_kind: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[UUID]
    subject_version: Mapped[int | None]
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
                actor_role=actor.role,
                provider_name=actor.provider_name,
                on_behalf_of=actor.on_behalf_of,
                organisation_id=actor.organisation_id,
                request_id=self._context.request_id,
                action=entry.action,
                subject_kind=entry.subject.kind,
                subject_id=entry.subject.id,
                subject_version=entry.version,
                schema_version=entry.schema_version,
                snapshot=dict(entry.snapshot),
                occurred_at=now,
                created_at=now,
            )
        )


@dataclass(frozen=True)
class Save:
    """Who saved one version of a record, and when."""

    saved_at: datetime
    actor_kind: ActorKind
    actor_id: UUID | None
    actor_role: str | None
    organisation_id: UUID | None


def save_of(session: Session, subject: Subject, version: int) -> Save | None:
    row = session.scalars(
        select(AuditEntryRow)
        .where(
            AuditEntryRow.subject_kind == subject.kind,
            AuditEntryRow.subject_id == subject.id,
            AuditEntryRow.subject_version == version,
        )
        .order_by(AuditEntryRow.occurred_at.desc())
        .limit(1)
    ).one_or_none()
    if row is None:
        return None
    return Save(
        saved_at=row.occurred_at,
        actor_kind=ActorKind(row.actor_kind),
        actor_id=row.actor_id,
        actor_role=row.actor_role,
        organisation_id=row.organisation_id,
    )
