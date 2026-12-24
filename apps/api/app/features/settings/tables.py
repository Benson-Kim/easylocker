from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.settings.domain.scopes import ScopeKind, SettingScope
from app.shared.database import APPEND_ONLY, Base, Created, Identified, one_of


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
