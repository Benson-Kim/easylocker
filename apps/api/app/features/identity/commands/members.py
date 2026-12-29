from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.identity.commands.throttle import Quota
from app.features.identity.domain.contact import phone_number
from app.features.identity.domain.limits import (
    INVITATIONS_BEFORE_APPROVAL,
    INVITATIONS_PER_ORGANISATION,
    INVITATIONS_PER_PERSON,
)
from app.features.identity.domain.membership import Invitee, Membership, MemberStatus
from app.features.identity.domain.organisation import Organisation, OrganisationStatus
from app.features.identity.domain.roles import ADMINISTRATORS, OrganisationKind, Role
from app.features.identity.domain.staff import APPROVERS, makes_staff
from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.domain.staff_request import StaffRequest, StaffRequestStatus
from app.features.identity.domain.user import User
from app.features.identity.events import ROLE_ENDED
from app.features.identity.policy import ChangeFromOutside, IdentityPolicy
from app.features.identity.ports import (
    Memberships,
    Organisations,
    StaffNotices,
    StaffRequests,
    StaffRules,
    Users,
)
from app.shared.errors import Conflict, NotFound, StaleVersion, Unauthenticated
from app.shared.fresh import require_fresh_sign_in
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


@dataclass(frozen=True)
class InviteMember:
    organisation_id: UUID
    full_name: str
    phone: str
    role: Role
    reason: str | None = None


@dataclass(frozen=True)
class ChangeRole:
    organisation_id: UUID
    member_id: UUID
    version: int
    role: Role
    reason: str | None = None


@dataclass(frozen=True)
class RemoveMember:
    organisation_id: UUID
    member_id: UUID
    version: int
    reason: str | None = None


class MemberCommands:
    """Changes to who belongs to an organisation. Each holds the organisation's row, so that two
    administrators cannot remove each other at the same moment and leave nobody in charge.

    The person is held before the organisation, so that two answers at the same moment cannot make
    one person both staff and a member elsewhere."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        organisations: Organisations,
        memberships: Memberships,
        audit: AuditTrail,
        outbox: Outbox,
        policy: IdentityPolicy,
        quota: Quota,
        staff_requests: StaffRequests,
        staff_notices: StaffNotices,
        staff_rules: StaffRules,
    ) -> None:
        self._context = context
        self._users = users
        self._organisations = organisations
        self._memberships = memberships
        self._audit = audit
        self._outbox = outbox
        self._policy = policy
        self._quota = quota
        self._staff_requests = staff_requests
        self._staff_notices = staff_notices
        self._staff_rules = staff_rules

    def permit(self, organisation_id: UUID) -> None:
        self._organisation(organisation_id, locked=False)

    def permit_answering(self) -> None:
        self._policy.own_account(self._context.actor)

    def invite(self, command: InviteMember) -> Membership:
        """Adds a role to someone who already belongs here, and otherwise asks for their consent.
        The answer is the same whether or not the number already had an account."""
        organisation = self._organisation(command.organisation_id, locked=False)
        staff = makes_staff(organisation.kind, command.role)
        if staff:
            self.require_fresh_sign_in()
        phone = phone_number(command.phone, organisation.country)
        self.count_invitation(organisation)
        return self._give(command, phone, alone=staff)

    def give_agreed(self, command: InviteMember) -> Membership:
        """What invite does, for a staff role that two people agreed to."""
        return self._give(command, command.phone, alone=False, agreed=True)

    def _give(
        self, command: InviteMember, phone: str, *, alone: bool, agreed: bool = False
    ) -> Membership:
        now = self._context.now()
        user_id = self._users.add_unless_phone_known(
            User.known_by_phone(uuid4(), phone, command.full_name, now)
        )
        self._users.hold(user_id)
        organisation = self._organisation(command.organisation_id, locked=True, agreed=agreed)
        if organisation.kind is OrganisationKind.OPERATOR:
            self._policy.give_for(self._context.actor, user_id)
        if alone:
            self._require_first_colleague(organisation, command.role)
        self._check_from_outside(organisation, user_id, command.reason, gives_a_role=True)
        held = self._memberships.of_person(organisation.id, user_id)
        belongs = any(member.status is MemberStatus.ACTIVE for member in held)
        if belongs:
            self._check_ready_for(organisation.kind, command.role, user_id)
        invitee = None if belongs else Invitee(command.full_name, phone)
        earlier = next((member for member in held if member.role is command.role), None)
        if earlier is not None:
            before = earlier.version
            renews = agreed or earlier.has_ended(self._staff_rules.invitation_valid_for(now), now)
            earlier.join_again(now, invitee, renews=renews)
            saved = self._save("member.invited", earlier, before, command.reason)
            return self._given_alone(saved, command.reason) if alone else saved
        member = Membership.join(
            uuid4(),
            organisation.id,
            organisation.kind,
            user_id,
            command.role,
            now,
            invitee=invitee,
        )
        self._memberships.add(member)
        self._record("member.invited", member, command.reason)
        return self._given_alone(member, command.reason) if alone else member

    def change_role(self, command: ChangeRole) -> Membership:
        """The answer is the membership with the new role. It is another record when the person
        held that role before, because a role is recorded once for each person."""
        return self._change_role(command, agreed=False)

    def change_agreed(self, command: ChangeRole) -> Membership:
        """What change_role does, for a staff role that two people agreed to."""
        return self._change_role(command, agreed=True)

    def check_colleague(self, organisation_id: UUID, phone: str, role: Role) -> None:
        """Before a second person is asked. What it finds out about somebody who does not belong
        here is left for them to hear."""
        person_id = self._users.id_of_phone(phone)
        if person_id is None:
            return
        self._policy.give_for(self._context.actor, person_id)
        held = self._memberships.of_person(organisation_id, person_id)
        if any(member.status is MemberStatus.ACTIVE for member in held):
            self._check_ready_for(OrganisationKind.OPERATOR, role, person_id)

    def check_change(self, organisation: Organisation, command: ChangeRole) -> None:
        member = self._member(organisation, command.member_id)
        if member.version != command.version:
            raise StaleVersion
        self._policy.give_for(self._context.actor, member.user_id)
        if member.status is MemberStatus.ACTIVE:
            self._check_ready_for(
                organisation.kind, command.role, member.user_id, leaving=member.role
            )

    def staff_organisation(self, organisation_id: UUID) -> Organisation:
        """The operator's, for whoever manages its people."""
        organisation = self._organisation(organisation_id, locked=False)
        if organisation.kind is not OrganisationKind.OPERATOR:
            raise NotFound("Organisation not found.")
        return organisation

    def _change_role(self, command: ChangeRole, *, agreed: bool) -> Membership:
        self._hold_person_behind(command.organisation_id, command.member_id, agreed=agreed)
        organisation = self._organisation(command.organisation_id, locked=True, agreed=agreed)
        now = self._context.now()
        member = self._member(organisation, command.member_id, agreed=agreed)
        alone = not agreed and makes_staff(organisation.kind, command.role)
        if organisation.kind is OrganisationKind.OPERATOR:
            if alone or (not agreed and makes_staff(organisation.kind, member.role)):
                self.require_fresh_sign_in()
            self._policy.give_for(self._context.actor, member.user_id)
        if alone:
            self._require_first_colleague(organisation, command.role)
        self._check_from_outside(organisation, member.user_id, command.reason, gives_a_role=True)
        if member.status is MemberStatus.ACTIVE:
            self._check_ready_for(
                organisation.kind, command.role, member.user_id, leaving=member.role
            )
        ruled, invitee = member.is_administrator, member.invitee
        held = self._memberships.of_person(organisation.id, member.user_id)
        earlier = next((other for other in held if other.role is command.role), None)
        if earlier is None:
            member.change_role(command.version, command.role, now)
            changed, before = member, command.version
        else:
            member.remove(command.version, now)
            before = earlier.version
            earlier.join_again(now, invitee)
            self._save("member.removed", member, command.version, command.reason)
            changed = earlier
        if ruled:
            self._keep_an_administrator(organisation, member)
        saved = self._save("member.role_changed", changed, before, command.reason)
        self._role_ended(member)
        return self._given_alone(saved, command.reason) if alone else saved

    def remove(self, command: RemoveMember) -> Membership:
        """One person does it at once. A colleague of the platform is removed only after a recent
        sign-in, or a stolen one could send everybody away."""
        organisation = self._organisation(command.organisation_id, locked=True)
        if organisation.kind is OrganisationKind.OPERATOR:
            self.require_fresh_sign_in()
        member = self._member(organisation, command.member_id)
        self._check_from_outside(organisation, member.user_id, command.reason, gives_a_role=False)
        ruled = member.is_administrator
        member.remove(command.version, self._context.now())
        if ruled:
            self._keep_an_administrator(organisation, member)
        saved = self._save("member.removed", member, command.version, command.reason)
        self._role_ended(member)
        return saved

    def answer_invitation(self, member_id: UUID, *, accepted: bool) -> Membership:
        user_id = self._context.actor.id
        if user_id is None:
            raise Unauthenticated
        self._users.hold(user_id)
        member = self._memberships.invitation_locked(user_id, member_id)
        if member is None:
            raise NotFound("Invitation not found.")
        now = self._context.now()
        if accepted:
            if member.has_ended(self._staff_rules.invitation_valid_for(now), now):
                raise _ended("This invitation has ended.")
            staff = self._memberships.is_staff(user_id)
            self._policy.join(member.organisation_kind, person_is_staff=staff)
            self._check_ready_for(member.organisation_kind, member.role, user_id)
            self._require_agreed(member)
        before = member.version
        member.answer(accepted, now)
        action = "member.invitation_accepted" if accepted else "member.invitation_declined"
        return self._save(action, member, before)

    def _reach(self, *, agreed: bool) -> Scope:
        """The second person may carry out what the first one, who manages staff, asked for."""
        actor = self._context.actor
        return self._policy.approve_staff(actor) if agreed else self._policy.manage_members(actor)

    def _organisation(
        self, organisation_id: UUID, *, locked: bool, agreed: bool = False
    ) -> Organisation:
        scope = self._reach(agreed=agreed)
        find = self._organisations.find_locked if locked else self._organisations.find
        organisation = find(scope, organisation_id)
        if organisation is None:
            raise NotFound("Organisation not found.")
        if not agreed:
            self._policy.manage_members_of(self._context.actor, organisation.kind)
        return organisation

    def _member(
        self, organisation: Organisation, member_id: UUID, *, agreed: bool = False
    ) -> Membership:
        scope = self._reach(agreed=agreed)
        member = self._memberships.find_locked(scope, organisation.id, member_id)
        if member is None:
            raise NotFound("Member not found.")
        return member

    def _hold_person_behind(self, organisation_id: UUID, member_id: UUID, *, agreed: bool) -> None:
        scope = self._reach(agreed=agreed)
        person_id = self._memberships.person_of(scope, organisation_id, member_id)
        if person_id is not None:
            self._users.hold(person_id)

    def require_fresh_sign_in(self) -> None:
        """A stolen or forgotten sign-in is not enough to change who works for the platform."""
        within = self._staff_rules.fresh_for(self._context.now())
        require_fresh_sign_in(self._context, within)

    def _require_first_colleague(self, organisation: Organisation, role: Role) -> None:
        """Two people give a staff role. The first administrator has nobody to ask, and so brings
        in one person alone, who can be the second from then on. The caller holds the
        organisation, so that this happens once."""
        me = self._context.actor.id
        if me is None or self._memberships.had_another_approver(organisation.id, me):
            raise Conflict(
                "Two people give a role with the platform. Ask for it, and a colleague agrees.",
                code="second_person_needed",
            )
        if role not in APPROVERS:
            raise Conflict(
                "Your first colleague has to be able to approve the next ones. Start with somebody"
                " for operations, or another administrator.",
                code="approver_first",
            )

    def _given_alone(self, member: Membership, reason: str | None) -> Membership:
        me, now = self._context.actor.id, self._context.now()
        if me is None:
            raise Unauthenticated
        request = StaffRequest.without_a_second(
            member.organisation_id,
            member.id,
            member.role,
            reason or "The first colleague of the first administrator",
            me,
            StaffRequestStatus.ALONE,
            now,
        )
        self._staff_requests.add(request)
        first = StaffNoticeKind.FIRST_COLLEAGUE
        self._staff_notices.add(StaffNotice.about(first, me, now, request.id))
        return member

    def _require_agreed(self, member: Membership) -> None:
        """An invitation that one person sent before two were needed is not enough, and neither is
        one of people who may not agree to it any more."""
        if not makes_staff(member.organisation_kind, member.role):
            return
        given = self._staff_requests.last_given(member.id, member.role)
        if given is None:
            raise Conflict(
                "Two people have to agree to this role. Ask whoever invited you to ask for it"
                " again.",
                code="second_person_needed",
            )
        asker, second = given.requested_by, given.decided_by
        stands = asker is None or self._staff_rules.still_manages(asker)
        if not stands or (second is not None and not self._staff_rules.still_approves(second)):
            raise _ended("Somebody who agreed to this role has left.")

    def count_invitation(self, organisation: Organisation) -> None:
        self._quota.spend(str(self._context.actor.id), INVITATIONS_PER_PERSON)
        pending = organisation.status is OrganisationStatus.PENDING
        limit = INVITATIONS_BEFORE_APPROVAL if pending else INVITATIONS_PER_ORGANISATION
        self._quota.spend(str(organisation.id), limit)

    def _check_from_outside(
        self, organisation: Organisation, person_id: UUID, reason: str | None, *, gives_a_role: bool
    ) -> None:
        actor = self._context.actor
        if not self._policy.manages_from_outside(actor, organisation.kind):
            return
        ruler = ADMINISTRATORS.get(organisation.kind)
        ruled = ruler is not None and self._memberships.holders_of(organisation.id, ruler) > 0
        change = ChangeFromOutside(
            has_administrator=ruled,
            person_id=person_id,
            person_is_staff=self._memberships.is_staff(person_id),
            gives_a_role=gives_a_role,
            reason=reason,
        )
        self._policy.change_from_outside(actor, change)

    def _check_ready_for(
        self,
        kind: OrganisationKind,
        role: Role,
        person_id: UUID,
        *,
        leaving: Role | None = None,
    ) -> None:
        """Staff sign in with a password and a code. Without a password they would be shut out."""
        if not makes_staff(kind, role):
            return
        self._policy.become_staff(self._memberships.names_outside(person_id))
        held = set(self._memberships.roles_of(person_id)) - {leaving}
        self._policy.keep_apart(held, role)
        if not self._users.has_password(person_id):
            raise Conflict(
                "A password is needed before taking up this role. Set one first.",
                code="password_needed",
            )

    def _keep_an_administrator(self, organisation: Organisation, leaving: Membership) -> None:
        role = ADMINISTRATORS[organisation.kind]
        if self._memberships.holders_of(organisation.id, role, besides=leaving.user_id) == 0:
            raise Conflict(
                "This is the last administrator. Give someone else the role first.",
                code="last_administrator",
            )

    def _role_ended(self, member: Membership) -> None:
        self._outbox.enqueue(
            ROLE_ENDED,
            {"organisation_id": str(member.organisation_id)},
            subject=Subject("user", member.user_id),
        )

    def _save(
        self, action: str, member: Membership, expected_version: int, reason: str | None = None
    ) -> Membership:
        self._memberships.save(member, expected_version)
        self._record(action, member, reason)
        return member

    def _record(self, action: str, member: Membership, reason: str | None) -> None:
        subject = Subject("organisation_member", member.id)
        snapshot = member.snapshot() | ({"reason": reason} if reason else {})
        self._audit.record(AuditRecord(action, subject, snapshot, version=member.version))


def _ended(why: str) -> Conflict:
    return Conflict(f"{why} Ask for a new one.", code="invitation_ended")
