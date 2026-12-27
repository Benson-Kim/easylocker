from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.settings.domain.request import RequestStatus
from app.features.settings.domain.scopes import ScopeKind, SettingScope
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.versioning import Versioned


def stored_kind(scope: SettingScope) -> str | None:
    """The platform's own values have no scope columns."""
    return None if scope.kind is ScopeKind.PLATFORM else scope.kind.value


class SettingRow(Identified, Created, Base):
    __tablename__ = "setting"
    __table_args__ = (
        one_of("scope_kind", "organisation", "location", name="scope_kind"),
        CheckConstraint("(scope_kind IS NULL) = (scope_id IS NULL)", name="scope_is_complete"),
        CheckConstraint("revision >= 1", name="revision"),
        CheckConstraint("reason <> ''", name="reason"),
        CheckConstraint("approved_by <> changed_by", name="two_people"),
        UniqueConstraint(
            "name", "scope_kind", "scope_id", "revision", postgresql_nulls_not_distinct=True
        ),
        {"info": {APPEND_ONLY: True}},
    )

    name: Mapped[str] = mapped_column(Text)
    scope_kind: Mapped[str | None] = mapped_column(Text)
    scope_id: Mapped[UUID | None]
    value: Mapped[Any] = mapped_column(JSONB)
    effective_from: Mapped[datetime]
    revision: Mapped[int]
    changed_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    reason: Mapped[str | None] = mapped_column(Text)
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


class SettingRequestRow(Identified, Versioned, Updated, Base):
    """Settings belong to no organisation. The reason is what a person typed, so it stays here
    and out of the audit trail."""

    __tablename__ = "setting_request"
    __table_args__ = (
        one_of("scope_kind", "organisation", "location", name="scope_kind"),
        one_of("status", *(status.value for status in RequestStatus), name="status"),
        CheckConstraint("(scope_kind IS NULL) = (scope_id IS NULL)", name="scope_is_complete"),
        CheckConstraint("reason <> ''", name="reason"),
        CheckConstraint(
            "(status IN ('approved', 'declined')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)",
            name="decided",
        ),
        CheckConstraint("status <> 'approved' OR decided_by <> requested_by", name="two_people"),
        Index(
            "uq_setting_request_open",
            "name",
            "scope_kind",
            "scope_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=text("status = 'open'"),
        ),
        Index(None, "status", "created_at", "id"),
    )

    name: Mapped[str] = mapped_column(Text)
    scope_kind: Mapped[str | None] = mapped_column(Text)
    scope_id: Mapped[UUID | None]
    value: Mapped[Any] = mapped_column(JSONB)
    setting_revision: Mapped[int]
    effective_from: Mapped[datetime | None]
    reason: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    status: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime]
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
