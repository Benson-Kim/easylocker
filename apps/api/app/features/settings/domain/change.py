from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from app.features.settings.domain.registry import SettingKey
from app.features.settings.domain.scopes import SettingScope
from app.shared.errors import StaleVersion, ValidationFailed


@dataclass(frozen=True)
class SettingChange:
    """One value of one setting in one scope, from a moment on. Changes are only ever added.

    revision counts the changes of that setting in that scope, from 1.
    """

    id: UUID
    name: str
    scope: SettingScope
    value: Any
    effective_from: datetime
    revision: int
    changed_by: UUID
    created_at: datetime
    reason: str | None = field(default=None, repr=False)
    approved_by: UUID | None = None

    @classmethod
    def after(
        cls,
        latest_revision: int,
        key: SettingKey[Any],
        scope: SettingScope,
        value: Any,
        *,
        expected_revision: int,
        effective_from: datetime | None,
        changed_by: UUID,
        now: datetime,
        reason: str | None = None,
        approved_by: UUID | None = None,
    ) -> "SettingChange":
        if expected_revision != latest_revision:
            raise StaleVersion
        if scope.kind not in key.scopes:
            raise ValidationFailed(
                f"This setting cannot differ by {scope.kind.value}.", code="scope_not_allowed"
            )
        key.parse(value)
        if effective_from is not None and effective_from < now:
            raise ValidationFailed(
                "A setting cannot change in the past.", code="effective_in_the_past"
            )
        starts = effective_from or now
        revision = latest_revision + 1
        return cls(
            uuid4(),
            key.name,
            scope,
            value,
            starts,
            revision,
            changed_by,
            now,
            reason,
            approved_by,
        )
