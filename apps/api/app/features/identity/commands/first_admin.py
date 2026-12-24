from dataclasses import dataclass
from uuid import uuid4

from app.features.identity.domain.contact import email_address, phone_number
from app.features.identity.domain.membership import Membership
from app.features.identity.domain.organisation import LegalType, Organisation
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.domain.user import User, check_new_password
from app.features.identity.ports import (
    Memberships,
    OrganisationCodes,
    Organisations,
    Passwords,
    Users,
)
from app.shared.errors import Conflict
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret

OPERATOR_NAME = "EasyLocker"


@dataclass(frozen=True)
class CreateFirstAdmin:
    email: str
    full_name: str
    phone: str
    password: Secret


class FirstAdminCommands:
    """Everyone else is added by someone who can already sign in. This is how that starts."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        organisations: Organisations,
        memberships: Memberships,
        passwords: Passwords,
        codes: OrganisationCodes,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._users = users
        self._organisations = organisations
        self._memberships = memberships
        self._passwords = passwords
        self._codes = codes
        self._audit = audit

    def create(self, command: CreateFirstAdmin) -> None:
        if self._organisations.has_operator():
            raise Conflict("The operator already exists. An administrator can add people.")
        now = self._context.now()
        email, phone = email_address(command.email), phone_number(command.phone)
        check_new_password(command.password, email)
        user = User.known_by_phone(uuid4(), phone, command.full_name, now)
        user.replace_password_sign_in(email, self._passwords.hash(command.password), now)
        self._users.add(user)
        operator = Organisation.register(
            uuid4(),
            OrganisationKind.OPERATOR,
            self._codes.new(),
            LegalType.BUSINESS,
            OPERATOR_NAME,
            "KE",
            phone,
            now,
        )
        operator.open_for_business(now)
        self._organisations.add(operator)
        member = Membership.join(
            uuid4(), operator.id, operator.kind, user.id, Role.SYSTEM_ADMIN, now
        )
        self._memberships.add(member)
        for kind, record_id, version in (
            ("user", user.id, user.version),
            ("organisation", operator.id, operator.version),
            ("organisation_member", member.id, member.version),
        ):
            subject = Subject(kind, record_id)
            self._audit.record(AuditRecord(f"{kind}.seeded", subject, {}, version=version))
