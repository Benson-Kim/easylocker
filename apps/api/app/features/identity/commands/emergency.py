from uuid import UUID

from app.features.identity.domain.contact import phone_number
from app.features.identity.domain.emergency import NamedPerson
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import EmergencyContacts
from app.shared.errors import Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext

COUNTRY = "KE"


class NamingSomebody:
    """A person says whom to call when nobody can reach them at work. They can take it back."""

    def __init__(
        self,
        context: RequestContext,
        contacts: EmergencyContacts,
        audit: AuditTrail,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._contacts = contacts
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.own_account(self._context.actor)

    def name(self, contact: NamedPerson | None) -> None:
        user_id = self._own_id()
        if contact is not None:
            contact = NamedPerson(contact.name, phone_number(contact.phone, COUNTRY))
        self._contacts.set(user_id, contact, self._context.now())
        action = "user.emergency_contact_set" if contact else "user.emergency_contact_removed"
        self._audit.record(AuditRecord(action, Subject("user", user_id), {}))

    def own(self) -> NamedPerson | None:
        return self._contacts.of(self._own_id())

    def _own_id(self) -> UUID:
        user_id = self._context.actor.id
        if user_id is None:
            raise Unauthenticated
        return user_id
