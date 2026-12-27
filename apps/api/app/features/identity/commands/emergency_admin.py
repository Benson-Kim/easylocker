from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.features.identity.domain.contact import email_address, phone_number
from app.features.identity.domain.membership import Membership, MemberStatus
from app.features.identity.domain.notices import Notice
from app.features.identity.domain.organisation import Organisation
from app.features.identity.domain.roles import Role
from app.features.identity.domain.staff import APPROVERS
from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.domain.staff_request import StaffRequest, StaffRequestStatus
from app.features.identity.domain.user import User, check_new_password
from app.features.identity.events import NOTICE_DUE
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import (
    Memberships,
    Organisations,
    Passwords,
    Sessions,
    StaffNotices,
    StaffRequests,
    Users,
)
from app.shared.errors import Conflict, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret

SHORTEST_REASON = 10


@dataclass(frozen=True)
class MakeEmergencyAdmin:
    email: str
    full_name: str
    phone: str
    password: Secret
    reason: str = field(repr=False)


class EmergencyAdminCommands:
    """For when nobody is left who can ask or agree. It is run on the server, and it is on record
    as an emergency, with its reason. Everyone who can approve a colleague is told on their own
    phone."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        sessions: Sessions,
        organisations: Organisations,
        memberships: Memberships,
        requests: StaffRequests,
        notices: StaffNotices,
        passwords: Passwords,
        audit: AuditTrail,
        outbox: Outbox,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._users = users
        self._sessions = sessions
        self._organisations = organisations
        self._memberships = memberships
        self._requests = requests
        self._notices = notices
        self._passwords = passwords
        self._audit = audit
        self._outbox = outbox
        self._policy = policy

    def make(self, command: MakeEmergencyAdmin) -> None:
        if len(command.reason.strip()) < SHORTEST_REASON:
            raise ValidationFailed("Say in a sentence why this is needed.", code="reason_required")
        email, phone = email_address(command.email), phone_number(command.phone)
        check_new_password(command.password, email)
        user = self._person(phone, command.full_name)
        before = user.version
        user.replace_password_sign_in(
            email, self._passwords.hash(command.password), self._context.now()
        )
        if not self._users.save_unless_email_taken(user, before):
            raise Conflict("Another account has this email.", code="email_taken")
        ended = self._sessions.revoke_all(user.id, self._context.now())
        operator = self._organisations.operator_locked()
        if operator is None:
            raise Conflict("There is no operator yet. Create the first administrator instead.")
        colleagues = {
            person
            for role in APPROVERS
            for person in self._memberships.active_holders(operator.id, role)
        }
        member = self._member(operator, user.id)
        request = StaffRequest.without_a_second(
            operator.id,
            member.id,
            Role.SYSTEM_ADMIN,
            command.reason.strip(),
            None,
            StaffRequestStatus.EMERGENCY,
            self._context.now(),
        )
        self._requests.add(request)
        self._notices.add(
            StaffNotice.about(
                StaffNoticeKind.EMERGENCY_ADMIN, user.id, self._context.now(), request.id
            )
        )
        self._audit.record(
            AuditRecord(
                "staff.emergency_admin",
                Subject("staff_request", request.id),
                {**request.snapshot(), "user_id": str(user.id), "ended": ended},
                version=request.version,
            )
        )
        for person_id in colleagues - {user.id}:
            payload = {"notice": Notice.EMERGENCY_ADMIN.value}
            self._outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))

    def _person(self, phone: str, full_name: str) -> User:
        user_id = self._users.add_unless_phone_known(
            User.known_by_phone(uuid4(), phone, full_name, self._context.now())
        )
        user = self._users.by_id_locked(user_id)
        if user is None or not user.may_sign_in:
            raise Conflict("This account is closed. Use another phone number.")
        return user

    def _member(self, operator: Organisation, user_id: UUID) -> Membership:
        """The rules for whom a role fits still hold. Only the second person is left out."""
        now = self._context.now()
        self._policy.become_staff(self._memberships.names_outside(user_id))
        self._policy.keep_apart(self._memberships.roles_of(user_id), Role.SYSTEM_ADMIN)
        held = self._memberships.of_person(operator.id, user_id)
        earlier = next((member for member in held if member.role is Role.SYSTEM_ADMIN), None)
        if earlier is None:
            member = Membership.join(
                uuid4(), operator.id, operator.kind, user_id, Role.SYSTEM_ADMIN, now
            )
            self._memberships.add(member)
        elif earlier.status is MemberStatus.ACTIVE:
            return earlier
        else:
            member, before = earlier, earlier.version
            if member.status is MemberStatus.INVITED:
                member.answer(True, now)
            else:
                member.join_again(now, None)
            self._memberships.save(member, before)
        self._audit.record(
            AuditRecord(
                "member.joined",
                Subject("organisation_member", member.id),
                member.snapshot(),
                version=member.version,
            )
        )
        return member
