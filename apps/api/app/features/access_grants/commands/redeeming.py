from dataclasses import dataclass, field
from uuid import UUID

from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.refusals import refusals
from app.features.access_grants.domain.grant import GrantPurpose, RedeemResult
from app.features.access_grants.domain.guess_guard import decide_attempt
from app.features.access_grants.ports import (
    AccessGrants,
    GrantRules,
    Rejections,
    ServerKeys,
    Stored,
)
from app.shared.errors import NotFound, ValidationFailed
from app.shared.request_context import RequestContext
from app.shared.secret import Secret
from easylocker_rules import CodeEntry

TOO_MANY_TRIES = "too_many_tries"


@dataclass(frozen=True)
class RedeemCode:
    """A code typed while the device is online. `source_id` is the device, or the person where
    there is no device: whoever could be guessing. `handover_id` is the one the custody event
    will carry."""

    grant_id: UUID
    handover_id: UUID
    code: Secret
    source_id: UUID
    phone_suffix: Secret | None = field(default=None)
    location_id: UUID | None = None
    rider_id: UUID | None = None


@dataclass(frozen=True)
class RedeemAnswer:
    """`reason` is a `RedeemResult`, or `too_many_tries`. Commit whatever the answer: a wrong
    code was counted, and rolling back would forget it."""

    accepted: bool
    reason: str


class Redeeming:
    def __init__(
        self,
        context: RequestContext,
        grants: AccessGrants,
        rejections: Rejections,
        rules: GrantRules,
        keys: ServerKeys,
        journal: GrantJournal,
    ) -> None:
        self._context = context
        self._grants = grants
        self._rejections = rejections
        self._rules = rules
        self._keys = keys
        self._journal = journal

    def redeem(self, command: RedeemCode) -> RedeemAnswer:
        stored = self._grants.find(command.grant_id)
        if stored is None:
            raise NotFound("There is no such code.")
        entry = _entry(command, stored.grant.scope.purpose)
        if self._is_guessing(stored, command):
            return RedeemAnswer(False, TOO_MANY_TRIES)
        return self._check(stored, command, entry)

    def _is_guessing(self, stored: Stored, command: RedeemCode) -> bool:
        now = self._context.now()
        rules = self._rules.at(now)
        recent = self._rejections.recent(
            parcel_id=stored.grant.scope.parcel_id,
            location_id=command.location_id,
            source_id=command.source_id,
            since=now - rules.guess_window,
        )
        decision = decide_attempt(recent, rules.guesses)
        if not decision.allowed:
            self._journal.note(
                "access_grant.guessing_stopped",
                stored.grant,
                exceeded=[scope.value for scope in decision.exceeded],
                source_id=str(command.source_id),
            )
        return not decision.allowed

    def _check(self, stored: Stored, command: RedeemCode, entry: CodeEntry) -> RedeemAnswer:
        grant, now = stored.grant, self._context.now()
        key = self._keys.named(grant.server_key_id)
        before = grant.attempts, grant.status
        with refusals():
            if grant.confirms(entry, command.handover_id, key):
                return RedeemAnswer(True, RedeemResult.ACCEPTED.value)
            outcome = grant.redeem(entry, command.handover_id, key, now, command.rider_id)
        accepted = outcome.result is RedeemResult.ACCEPTED
        guessed_again = grant.custody_event_due and not accepted
        if outcome.result is RedeemResult.WRONG_CODE or guessed_again:
            self._rejections.add(
                grant, location_id=command.location_id, source_id=command.source_id, at=now
            )
        if (grant.attempts, grant.status) != before:
            self._journal.save(
                stored,
                "access_grant.consumed" if accepted else "access_grant.refused",
                outcome.events,
                result=outcome.result.value,
                handover_id=str(command.handover_id),
                source_id=str(command.source_id),
            )
        if outcome.result is RedeemResult.EXPIRED and grant.status is not before[1]:
            self._journal.ask_for_grants(grant.scope.parcel_id)
        return RedeemAnswer(accepted, outcome.result.value)


def _entry(command: RedeemCode, purpose: GrantPurpose) -> CodeEntry:
    """Only a hand-over is proved with digits of a phone as well."""
    suffix = None
    if purpose is GrantPurpose.HANDOVER:
        if command.phone_suffix is None:
            raise ValidationFailed("Type the last four digits of the recipient's phone as well.")
        suffix = command.phone_suffix.reveal()
    entry = CodeEntry(command.code.reveal(), suffix)
    if not entry.is_well_formed():
        raise ValidationFailed("The code or the phone digits are not complete.")
    return entry
