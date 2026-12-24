from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.registry import known
from app.features.settings.domain.scopes import SettingScope
from app.features.settings.policy import SettingsPolicy
from app.features.settings.ports import SettingChanges
from app.shared.errors import Forbidden
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class ChangeSetting:
    name: str
    scope: SettingScope
    value: Any
    version: int
    effective_from: datetime | None = None
    reason: str | None = field(default=None, repr=False)


def setting_subject(name: str, scope: SettingScope) -> Subject:
    """Settings have names, and the audit trail wants ids: the same name and scope give the same
    id."""
    label = f"easylocker:setting:{name}:{scope.kind.value}:{scope.id or ''}"
    return Subject("setting", uuid5(NAMESPACE_URL, label))


class SettingCommands:
    def __init__(
        self,
        context: RequestContext,
        changes: SettingChanges,
        audit: AuditTrail,
        policy: SettingsPolicy,
    ) -> None:
        self._context = context
        self._changes = changes
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.manage(self._context.actor)

    def change(self, command: ChangeSetting) -> SettingChange:
        self.permit()
        change = SettingChange.after(
            self._changes.latest_revision(command.name, command.scope),
            known(command.name),
            command.scope,
            command.value,
            expected_revision=command.version,
            effective_from=command.effective_from,
            changed_by=self._person(),
            now=self._context.now(),
            reason=command.reason,
        )
        self._changes.add(change)
        self._record(change)
        return change

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Forbidden("Only a person can change a setting.")
        return self._context.actor.id

    def _record(self, change: SettingChange) -> None:
        snapshot = {
            "setting": change.name,
            "scope_kind": change.scope.kind.value,
            "scope_id": str(change.scope.id) if change.scope.id else None,
            "value": change.value,
            "effective_from": change.effective_from.isoformat(),
        }
        subject = setting_subject(change.name, change.scope)
        self._audit.record(
            AuditRecord("setting.changed", subject, snapshot, version=change.revision)
        )
