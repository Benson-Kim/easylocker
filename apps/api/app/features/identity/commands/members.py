from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.identity.domain.contact import phone_number
from app.features.identity.domain.membership import Invitee, Membership, MemberStatus
from app.features.identity.domain.organisation import Organisation
from app.features.identity.domain.roles import ADMINISTRATORS, Role
from app.features.identity.domain.user import User
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import Memberships, Organisations, Users
from app.shared.errors import Conflict, NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class InviteMember:
    organisation_id: UUID
    full_name: str
    phone: str
    role: Role


@dataclass(frozen=True)
class ChangeRole:
    organisation_id: UUID
    member_id: UUID
    version: int
    role: Role


@dataclass(frozen=True)
class RemoveMember:
    organisation_id: UUID
    member_id: UUID
    version: int


class MemberCommands:
    """Changes to who belongs to an organisation. Each holds the organisation's row, so that two
    administrators cannot remove each other at the same moment and leave nobody in charge."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        organisations: Organisations,
        memberships: Memberships,
        audit: AuditTrail,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._users = users
        self._organisations = organisations
        self._memberships = memberships
        self._audit = audit
        self._policy = policy

    def permit(self, organisation_id: UUID) -> None:
        self._organisation(organisation_id, locked=False)

    def permit_answering(self) -> None:
        self._policy.own_account(self._context.actor)

    def invite(self, command: InviteMember) -> Membership:
        """Adds a role to someone who already belongs here, and otherwise asks for their consent.
        The answer is the same whether or not the number already had an account."""
        organisation = self._organisation(command.organisation_id, locked=True)
        now = self._context.now()
        phone = phone_number(command.phone, organisation.country)
        user_id = self._users.add_unless_phone_known(
            User.known_by_phone(uuid4(), phone, command.full_name, now)
        )
        held = self._memberships.of_person(organisation.id, user_id)
        belongs = any(member.status is MemberStatus.ACTIVE for member in held)
        invitee = None if belongs else Invitee(command.full_name, phone)
        earlier = next((member for member in held if member.role is command.role), None)
        if earlier is not None:
            before = earlier.version
            earlier.join_again(now, invitee)
            return self._save("member.invited", earlier, before)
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
        self._record("member.invited", member)
        return member

    def change_role(self, command: ChangeRole) -> Membership:
        """The answer is the membership with the new role. It is another record when the person
        held that role before, because a role is recorded once for each person."""
        organisation = self._organisation(command.organisation_id, locked=True)
        now = self._context.now()
        member = self._member(organisation, command.member_id)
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
            self._save("member.removed", member, command.version)
            changed = earlier
        if ruled:
            self._keep_an_administrator(organisation, member)
        return self._save("member.role_changed", changed, before)

    def remove(self, command: RemoveMember) -> Membership:
        organisation = self._organisation(command.organisation_id, locked=True)
        member = self._member(organisation, command.member_id)
        ruled = member.is_administrator
        member.remove(command.version, self._context.now())
        if ruled:
            self._keep_an_administrator(organisation, member)
        return self._save("member.removed", member, command.version)

    def answer_invitation(self, member_id: UUID, *, accepted: bool) -> Membership:
        user_id = self._context.actor.id
        if user_id is None:
            raise Unauthenticated
        member = self._memberships.invitation_locked(user_id, member_id)
        if member is None:
            raise NotFound("Invitation not found.")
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

    def _keep_an_administrator(self, organisation: Organisation, leaving: Membership) -> None:
        role = ADMINISTRATORS[organisation.kind]
        if self._memberships.others_with_role(organisation.id, role, leaving.user_id) == 0:
            raise Conflict(
                "This is the last administrator. Give someone else the role first.",
                code="last_administrator",
            )

    def _save(self, action: str, member: Membership, expected_version: int) -> Membership:
        self._memberships.save(member, expected_version)
        self._record(action, member)
        return member

    def _record(self, action: str, member: Membership) -> None:
        subject = Subject("organisation_member", member.id)
        self._audit.record(AuditRecord(action, subject, member.snapshot(), version=member.version))
