"""What people may ask for: send a code again, or replace it. Nobody is ever shown one."""

from dataclasses import dataclass
from uuid import UUID

from app.features.access_grants.commands.issuing import Issuing
from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.refusals import refusals, require_no_hold
from app.features.access_grants.commands.throttle import SendingThrottle
from app.features.access_grants.domain.errors import TooManyCodesError
from app.features.access_grants.domain.grant import GrantPurpose, GrantStatus
from app.features.access_grants.domain.holder import CodeHolder, HolderKind
from app.features.access_grants.domain.needs import ParcelFacts, is_told_now
from app.features.access_grants.policy import AccessGrantPolicy
from app.features.access_grants.ports import (
    AccessGrants,
    GrantRules,
    Parcels,
    ReplaceReason,
    ResendReason,
    SecondPerson,
    Stored,
)
from app.shared.errors import Conflict, NotFound, StaleVersion
from app.shared.ports import Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from app.shared.uninvolved import Uninvolved


@dataclass(frozen=True)
class ResendCode:
    grant_id: UUID
    reason: ResendReason


@dataclass(frozen=True)
class ReplaceCode:
    grant_id: UUID
    version: int
    reason: ReplaceReason
    person_checked: bool = False
    approval_id: UUID | None = None


class Sending:
    def __init__(
        self,
        context: RequestContext,
        policy: AccessGrantPolicy,
        parcels: Parcels,
        grants: AccessGrants,
        issuing: Issuing,
        journal: GrantJournal,
        throttle: SendingThrottle,
        rules: GrantRules,
        second_person: SecondPerson,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._grants = grants
        self._issuing = issuing
        self._journal = journal
        self._throttle = throttle
        self._rules = rules
        self._second_person = second_person
        self._uninvolved = uninvolved

    def permit_managing(self) -> None:
        self._policy.manage(self._context.actor)

    def permit_resending_own(self) -> None:
        self._policy.resend_own(self._context.actor)

    def resend(self, command: ResendCode) -> Stored:
        """The same code, to the party that holds it. The person asking cannot choose where."""
        stored, parcel = self._managed(command.grant_id)
        if not parcel.is_on_hold and not is_told_now(parcel, stored.grant.scope):
            raise Conflict(
                "The parcel is not there yet. The code goes out when it arrives.",
                code="not_there_yet",
            )
        return self._send_again(stored, parcel, command.reason.value)

    def replace(self, command: ReplaceCode) -> Stored:
        stored, parcel = self._managed(command.grant_id)
        if stored.version != command.version:
            raise StaleVersion
        require_no_hold(parcel)
        self._throttle.count(self._context.actor, parcel.id)
        with refusals():
            checked = self._issuing.needs_a_check(stored.grant)
            if checked:
                self._require_check(command, parcel)
            was_locked = stored.grant.status is GrantStatus.LOCKED
            fresh = self._issuing.replace(
                stored, parcel, because=command.reason.value, person_checked=checked
            )
        if was_locked and stored.grant.scope.purpose is GrantPurpose.HANDOVER:
            self._parcels.leave_time_to_collect(parcel.id)
        return fresh

    def _require_check(self, command: ReplaceCode, parcel: ParcelFacts) -> None:
        """Someone may be guessing, so whoever asks for a code past the limit says that they
        checked the person. For goods of value, or of a value nobody stated, two people agree."""
        if not command.person_checked:
            raise TooManyCodesError("the person was not checked")
        above = self._rules.at(self._context.now()).second_person_above
        if parcel.declared_value is not None and parcel.declared_value <= above:
            return
        actor = self._context.actor
        if command.approval_id is None or actor.id is None:
            raise Conflict(
                "Two people have to agree to another code for this parcel. Ask for an approval.",
                code="second_person_needed",
            )
        self._second_person.require(command.approval_id, command.grant_id, actor.id)

    def resend_collect_code(self, parcel_id: UUID) -> Stored:
        """For the seller. It reaches the collect code and no other: the hand-over code belongs
        to the recipient."""
        scope = self._policy.resend_own(self._context.actor)
        parcel = self._parcels.lock(scope, parcel_id)
        if parcel is None:
            raise NotFound("Parcel not found.")
        seller = CodeHolder(HolderKind.SELLER, parcel.seller_id)
        for stored in self._grants.live_of_parcel(parcel.id):
            if stored.grant.scope.purpose is GrantPurpose.COLLECT and stored.holder == seller:
                return self._send_again(stored, parcel, "asked_by_holder")
        raise Conflict("The parcel has no collect code now.", code="grant_not_live")

    def _managed(self, grant_id: UUID) -> tuple[Stored, ParcelFacts]:
        scope: Scope = self._policy.manage(self._context.actor)
        parcel_id = self._grants.parcel_of(grant_id)
        parcel = self._parcels.lock(scope, parcel_id) if parcel_id else None
        stored = self._grants.find(grant_id) if parcel else None
        if parcel is None or stored is None:
            raise NotFound("There is no such code.")
        self._uninvolved.require(Subject("parcel", parcel.id), self._context.actor.id)
        return stored, parcel

    def _send_again(self, stored: Stored, parcel: ParcelFacts, reason: str) -> Stored:
        require_no_hold(parcel)
        grant = stored.grant
        if not grant.is_live or grant.has_expired(self._context.now()):
            raise Conflict("This code no longer works. Replace it.", code="grant_not_live")
        self._throttle.count(self._context.actor, parcel.id)
        self._journal.note("access_grant.resent", grant, reason=reason)
        self._journal.send_code(grant.id)
        return stored
