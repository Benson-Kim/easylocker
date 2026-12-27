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
from app.features.identity.domain.staff import makes_staff
from app.features.identity.domain.user import User
from app.features.identity.events import ROLE_ENDED
from app.features.identity.policy import ChangeFromOutside, IdentityPolicy
from app.features.identity.ports import Memberships, Organisations, Users
from app.shared.errors import Conflict, NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext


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
    ) -> None:
        self._context = context
        self._users = users
        self._organisations = organisations
        self._memberships = memberships
        self._audit = audit
        self._outbox = outbox
        self._policy = policy
        self._quota = quota

    def permit(self, organisation_id: UUID) -> None:
        self._organisation(organisation_id, locked=False)

    def permit_answering(self) -> None:
        self._policy.own_account(self._context.actor)

    def invite(self, command: InviteMember) -> Membership:
        """Adds a role to someone who already belongs here, and otherwise asks for their consent.
        The answer is the same whether or not the number already had an account."""
        organisation = self._organisation(command.organisation_id, locked=False)
        phone = phone_number(command.phone, organisation.country)
        self._count_invitation(organisation)
        now = self._context.now()
        user_id = self._users.add_unless_phone_known(
            User.known_by_phone(uuid4(), phone, command.full_name, now)
        )
        self._users.hold(user_id)
        organisation = self._organisation(command.organisation_id, locked=True)
        self._check_from_outside(organisation, user_id, command.reason, gives_a_role=True)
        held = self._memberships.of_person(organisation.id, user_id)
        belongs = any(member.status is MemberStatus.ACTIVE for member in held)
        if belongs:
            self._check_ready_for(organisation.kind, command.role, user_id)
        invitee = None if belongs else Invitee(command.full_name, phone)
        earlier = next((member for member in held if member.role is command.role), None)
        if earlier is not None:
            before = earlier.version
            earlier.join_again(now, invitee)
            return self._save("member.invited", earlier, before, command.reason)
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
        return member

    def change_role(self, command: ChangeRole) -> Membership:
        """The answer is the membership with the new role. It is another record when the person
        held that role before, because a role is recorded once for each person."""
        self._hold_person_behind(command.organisation_id, command.member_id)
        organisation = self._organisation(command.organisation_id, locked=True)
        now = self._context.now()
        member = self._member(organisation, command.member_id)
        self._check_from_outside(organisation, member.user_id, command.reason, gives_a_role=True)
        if member.status is MemberStatus.ACTIVE:
            self._check_ready_for(organisation.kind, command.role, member.user_id)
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
        return saved

    def remove(self, command: RemoveMember) -> Membership:
        organisation = self._organisation(command.organisation_id, locked=True)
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
        if accepted:
            staff = self._memberships.is_staff(user_id)
            self._policy.join(member.organisation_kind, person_is_staff=staff)
            self._check_ready_for(member.organisation_kind, member.role, user_id)
        before = member.version
        member.answer(accepted, self._context.now())
        action = "member.invitation_accepted" if accepted else "member.invitation_declined"
        return self._save(action, member, before)

    def _organisation(self, organisation_id: UUID, *, locked: bool) -> Organisation:
        actor = self._context.actor
        scope = self._policy.manage_members(actor)
        find = self._organisations.find_locked if locked else self._organisations.find
        organisation = find(scope, organisation_id)
        if organisation is None:
            raise NotFound("Organisation not found.")
        self._policy.manage_members_of(actor, organisation.kind)
        return organisation

    def _member(self, organisation: Organisation, member_id: UUID) -> Membership:
        scope = self._policy.manage_members(self._context.actor)
        member = self._memberships.find_locked(scope, organisation.id, member_id)
        if member is None:
            raise NotFound("Member not found.")
        return member

    def _hold_person_behind(self, organisation_id: UUID, member_id: UUID) -> None:
        scope = self._policy.manage_members(self._context.actor)
        person_id = self._memberships.person_of(scope, organisation_id, member_id)
        if person_id is not None:
            self._users.hold(person_id)

    def _count_invitation(self, organisation: Organisation) -> None:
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

    def _check_ready_for(self, kind: OrganisationKind, role: Role, person_id: UUID) -> None:
        """Staff sign in with a password and a code. Without a password they would be shut out."""
        if not makes_staff(kind, role):
            return
        self._policy.become_staff(self._memberships.names_outside(person_id))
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
