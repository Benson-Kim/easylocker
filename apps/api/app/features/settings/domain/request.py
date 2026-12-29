from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.registry import SettingKey
from app.features.settings.domain.scopes import SettingScope
from app.shared.errors import Conflict, Forbidden, StaleVersion


class RequestStatus(str, Enum):
    OPEN = "open"
    APPROVED = "approved"
    DECLINED = "declined"
    LAPSED = "lapsed"


def already_asked() -> Conflict:
    return Conflict(
        "Someone already asked to change this setting. Approve or decline that request.",
        code="setting_already_requested",
    )


@dataclass
class SettingRequest:
    """One person asks for a value, and it is set the moment a colleague agrees to exactly that
    one. setting_revision is what the first saw: when the setting changed since, the request no
    longer fits."""

    id: UUID
    name: str
    scope: SettingScope
    value: Any
    setting_revision: int
    effective_from: datetime | None
    reason: str = field(repr=False)
    requested_by: UUID
    status: RequestStatus
    expires_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def ask(
        cls,
        latest_revision: int,
        key: SettingKey[Any],
        scope: SettingScope,
        value: Any,
        *,
        expected_revision: int,
        effective_from: datetime | None,
        reason: str,
        by: UUID,
        valid_for: timedelta,
        now: datetime,
    ) -> "SettingRequest":
        if not key.needs_two:
            raise Conflict(
                "One person may change this setting. Change it directly.", code="one_is_enough"
            )
        wanted = SettingChange.after(
            latest_revision,
            key,
            scope,
            value,
            expected_revision=expected_revision,
            effective_from=effective_from,
            changed_by=by,
            now=now,
            reason=reason,
        )
        return cls(
            id=uuid4(),
            name=wanted.name,
            scope=scope,
            value=value,
            setting_revision=latest_revision,
            effective_from=effective_from,
            reason=reason,
            requested_by=by,
            status=RequestStatus.OPEN,
            expires_at=now + valid_for,
            decided_by=None,
            decided_at=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def has_expired(self, now: datetime) -> bool:
        return self.expires_at <= now

    def approve(
        self, latest_revision: int, key: SettingKey[Any], by: UUID, now: datetime
    ) -> SettingChange:
        """The change to record. A planned moment that passed while it waited becomes now."""
        self._require_open()
        if self.has_expired(now):
            raise Conflict("This request is too old. Ask again.", code="approval_expired")
        if by == self.requested_by:
            raise Forbidden(
                "Someone else has to approve what you asked for.", code="second_person_needed"
            )
        if latest_revision != self.setting_revision:
            raise StaleVersion("The setting changed after this was asked. Ask again.")
        change = SettingChange.after(
            latest_revision,
            key,
            self.scope,
            self.value,
            expected_revision=self.setting_revision,
            effective_from=max(self.effective_from, now) if self.effective_from else None,
            changed_by=self.requested_by,
            now=now,
            reason=self.reason,
            approved_by=by,
        )
        self._decide(RequestStatus.APPROVED, by, now)
        return change

    def decline(self, by: UUID, now: datetime) -> None:
        """Whoever asked may take it back this way."""
        self._require_open()
        self._decide(RequestStatus.DECLINED, by, now)

    def lapse(self, now: datetime) -> None:
        """Nobody can approve it any more."""
        self._require_open()
        self.status = RequestStatus.LAPSED
        self._touch(now)

    def _require_open(self) -> None:
        if self.status is not RequestStatus.OPEN:
            raise Conflict(f"This request was already {self.status.value}.", code="request_closed")

    def _decide(self, status: RequestStatus, by: UUID, now: datetime) -> None:
        self.status = status
        self.decided_by = by
        self.decided_at = now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {
            "setting": self.name,
            "scope_kind": self.scope.kind.value,
            "scope_id": str(self.scope.id) if self.scope.id else None,
            "value": self.value,
            "status": self.status.value,
            "requested_by": str(self.requested_by),
        }
