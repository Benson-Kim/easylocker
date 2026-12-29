from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.registry import (
    APPROVALS_VALID_HOURS,
    STAFF_FRESH_MINUTES,
    known,
)
from app.features.settings.domain.request import SettingRequest, already_asked
from app.features.settings.domain.scopes import SettingScope
from app.features.settings.policy import SettingsPolicy
from app.features.settings.ports import (
    SettingChanges,
    SettingRequests,
    SettingValues,
    Standing,
)
from app.shared.errors import AskerLeft, Conflict, Forbidden, NotFound
from app.shared.fresh import require_fresh_sign_in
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
        if known(command.name).takes_two(command.value):
            raise Conflict(
                "Two people change this setting. Ask for it, and a colleague agrees.",
                code="second_person_needed",
            )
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
        self.record(change)
        return change

    def record(self, change: SettingChange) -> None:
        self._changes.add(change)
        self._record(change)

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
            "approved_by": str(change.approved_by) if change.approved_by else None,
        }
        subject = setting_subject(change.name, change.scope)
        self._audit.record(
            AuditRecord("setting.changed", subject, snapshot, version=change.revision)
        )


@dataclass(frozen=True)
class SettingDecision:
    request_id: UUID
    version: int


class SettingRequestCommands:
    """For the settings that take two people. One asks, and the value is set when another agrees."""

    def __init__(
        self,
        context: RequestContext,
        requests: SettingRequests,
        changes: SettingChanges,
        settings: SettingCommands,
        values: SettingValues,
        standing: Standing,
        audit: AuditTrail,
        policy: SettingsPolicy,
    ) -> None:
        self._context = context
        self._requests = requests
        self._changes = changes
        self._settings = settings
        self._values = values
        self._standing = standing
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.manage(self._context.actor)

    def ask(self, command: ChangeSetting) -> SettingRequest:
        self.permit()
        self._require_fresh()
        now = self._context.now()
        request = SettingRequest.ask(
            self._changes.latest_revision(command.name, command.scope),
            known(command.name),
            command.scope,
            command.value,
            expected_revision=command.version,
            effective_from=command.effective_from,
            reason=command.reason or "",
            by=self._person(),
            valid_for=timedelta(hours=self._values.value(APPROVALS_VALID_HOURS, now)),
            now=now,
        )
        self._replace_outdated(request)
        self._requests.add(request)
        self._record("setting.requested", request)
        return request

    def approve(self, command: SettingDecision) -> SettingRequest:
        self.permit()
        self._require_fresh()
        request = self._at_version(command)
        change = request.approve(
            self._changes.latest_revision(request.name, request.scope),
            known(request.name),
            self._person(),
            self._context.now(),
        )
        if not self._standing.may_still_ask(request.requested_by):
            raise AskerLeft
        self._requests.save(request, command.version)
        self._settings.record(change)
        self._record("setting.request_approved", request)
        return request

    def decline(self, command: SettingDecision) -> SettingRequest:
        self.permit()
        request = self._at_version(command)
        request.decline(self._person(), self._context.now())
        self._requests.save(request, command.version)
        self._record("setting.request_declined", request)
        return request

    def _replace_outdated(self, wanted: SettingRequest) -> None:
        earlier = self._requests.open_for(wanted.name, wanted.scope)
        if earlier is None:
            return
        now = self._context.now()
        if not earlier.has_expired(now) and earlier.setting_revision == wanted.setting_revision:
            raise already_asked()
        before = earlier.version
        earlier.lapse(now)
        self._requests.save(earlier, before)
        self._record("setting.request_lapsed", earlier)

    def _at_version(self, command: SettingDecision) -> SettingRequest:
        request = self._requests.find_locked(command.request_id)
        if request is None:
            raise NotFound("Request not found.")
        request.require_version(command.version)
        return request

    def _require_fresh(self) -> None:
        minutes = self._values.value(STAFF_FRESH_MINUTES, self._context.now())
        require_fresh_sign_in(self._context, timedelta(minutes=minutes))

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Forbidden("Only a person can change a setting.")
        return self._context.actor.id

    def _record(self, action: str, request: SettingRequest) -> None:
        subject = Subject("setting_request", request.id)
        self._audit.record(
            AuditRecord(action, subject, request.snapshot(), version=request.version)
        )
