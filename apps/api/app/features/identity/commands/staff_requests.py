from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from uuid import UUID

from app.features.identity.commands.members import ChangeRole, InviteMember, MemberCommands
from app.features.identity.domain.contact import phone_number
from app.features.identity.domain.membership import Membership
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.domain.staff import APPROVERS, makes_staff
from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.domain.staff_request import (
    NewColleague,
    PresentRole,
    StaffRequest,
    already_asked,
)
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import StaffNotices, StaffRequests, StaffRules
from app.shared.errors import AskerLeft, Conflict, NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class AskForStaff:
    """Either a person, or a member whose role is to change."""

    organisation_id: UUID
    about: NewColleague | PresentRole
    role: Role
    reason: str = field(repr=False)


@dataclass(frozen=True)
class StaffDecision:
    request_id: UUID
    version: int


class StaffRequestCommands:
    """A role with the platform is given by two people: one who manages staff asks, and a second
    one, of operations or another administrator, agrees."""

    def __init__(
        self,
        context: RequestContext,
        requests: StaffRequests,
        members: MemberCommands,
        rules: StaffRules,
        notices: StaffNotices,
        audit: AuditTrail,
        policy: IdentityPolicy,
        tell_others: Callable[[Collection[UUID]], None],
    ) -> None:
        self._context = context
        self._requests = requests
        self._members = members
        self._rules = rules
        self._notices = notices
        self._tell_others = tell_others
        self._audit = audit
        self._policy = policy

    def permit_asking(self) -> None:
        self._policy.review_staff(self._context.actor)

    def permit_deciding(self) -> None:
        self._policy.approve_staff(self._context.actor)

    def ask(self, command: AskForStaff) -> StaffRequest:
        self.permit_asking()
        organisation = self._members.staff_organisation(command.organisation_id)
        self._members.require_fresh_sign_in()
        if not makes_staff(OrganisationKind.OPERATOR, command.role):
            raise Conflict("One person may give this role. Give it directly.", code="one_is_enough")
        about = command.about
        if isinstance(about, NewColleague):
            about = NewColleague(about.full_name, phone_number(about.phone, organisation.country))
            self._members.count_invitation(organisation)
            self._members.check_colleague(organisation.id, about.phone, command.role)
        else:
            change = ChangeRole(organisation.id, about.member_id, about.version, command.role)
            self._members.check_change(organisation, change)
        now = self._context.now()
        self._replace_expired(organisation.id, about)
        request = StaffRequest.ask(
            organisation.id,
            about,
            command.role,
            command.reason,
            self._person(),
            self._rules.request_valid_for(now),
            now,
        )
        self._requests.add(request)
        self._record("staff.requested", request)
        return request

    def approve(self, command: StaffDecision) -> StaffRequest:
        self.permit_deciding()
        self._members.require_fresh_sign_in()
        request = self._at_version(command)
        request.approve(self._person(), self._context.now())
        if request.requested_by is None or not self._rules.still_manages(request.requested_by):
            raise AskerLeft
        member = self._give(request)
        request.gave(member.id)
        self._requests.save(request, command.version)
        self._record("staff.request_approved", request)
        if request.role in APPROVERS:
            self._announce(request, member.user_id)
        return request

    def decline(self, command: StaffDecision) -> StaffRequest:
        self.permit_deciding()
        request = self._at_version(command)
        request.decline(self._person(), self._context.now())
        self._requests.save(request, command.version)
        self._record("staff.request_declined", request)
        return request

    def _announce(self, request: StaffRequest, person_id: UUID) -> None:
        """Whoever can agree to things from now on is made known to those who had no part in it."""
        now, kind = self._context.now(), StaffNoticeKind.NEW_APPROVER
        self._notices.add(StaffNotice.about(kind, person_id, now, request.id))
        self._tell_others({person_id, request.requested_by or person_id, self._person()})

    def _give(self, request: StaffRequest) -> Membership:
        about, role, reason = request.about, request.role, request.reason
        if isinstance(about, NewColleague):
            invited = InviteMember(
                request.organisation_id, about.full_name, about.phone, role, reason
            )
            return self._members.give_agreed(invited)
        change = ChangeRole(request.organisation_id, about.member_id, about.version, role, reason)
        return self._members.change_agreed(change)

    def _replace_expired(self, organisation_id: UUID, about: NewColleague | PresentRole) -> None:
        earlier = self._requests.open_about(organisation_id, about)
        if earlier is None:
            return
        now = self._context.now()
        if not earlier.has_expired(now):
            raise already_asked()
        before = earlier.version
        earlier.lapse(now)
        self._requests.save(earlier, before)
        self._record("staff.request_lapsed", earlier)

    def _at_version(self, command: StaffDecision) -> StaffRequest:
        scope = self._policy.approve_staff(self._context.actor)
        request = self._requests.find_locked(scope, command.request_id)
        if request is None:
            raise NotFound("Request not found.")
        request.require_version(command.version)
        return request

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Unauthenticated
        return self._context.actor.id

    def _record(self, action: str, request: StaffRequest) -> None:
        subject = Subject("staff_request", request.id)
        self._audit.record(
            AuditRecord(action, subject, request.snapshot(), version=request.version)
        )
