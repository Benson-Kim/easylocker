from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

from app.features.parcels.commands import refusals
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.domain.address import Address, Pin
from app.features.parcels.domain.saved_recipient import SavedRecipient
from app.features.parcels.domain.values import ConfirmedPhone, RecipientSnapshot
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import Addresses, PhoneAlreadySavedError, SavedRecipients
from app.shared.errors import Forbidden, StaleVersion
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


@dataclass(frozen=True)
class AddAddress:
    text: str = field(repr=False)
    landmark: str | None = field(repr=False)
    pin: tuple[float, float] | None = field(repr=False)
    area: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class PhoneEntry:
    number: str = field(repr=False)
    confirmation: str = field(repr=False)


@dataclass(frozen=True)
class SaveRecipient:
    name: str = field(repr=False)
    phone: PhoneEntry
    email: str | None = field(repr=False)
    address_id: UUID | None


@dataclass(frozen=True)
class EditRecipient:
    """`changes` holds only the fields that were sent. None clears an optional one."""

    recipient_id: UUID
    version: int
    changes: Mapping[str, Any] = field(repr=False)


def _own_organisation(scope: Scope) -> str:
    if scope.organisation_id is None:
        raise Forbidden
    return str(scope.organisation_id)


class AddAddressHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        addresses: Addresses,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._addresses = addresses
        self._audit = audit

    def permit(self) -> None:
        self._policy.book(self._context.actor)

    def handle(self, command: AddAddress) -> Address:
        organisation_id = _own_organisation(self._policy.book(self._context.actor))
        with telling_the_person():
            address = Address(
                id=str(uuid4()),
                organisation_id=organisation_id,
                text=command.text,
                landmark=command.landmark,
                area=command.area,
                pin=Pin(*command.pin) if command.pin else None,
            )
        self._addresses.add(address, self._context.now())
        subject = Subject("address", UUID(address.id))
        self._audit.record(AuditRecord("address.added", subject, {}))
        return address


class RecipientHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        recipients: SavedRecipients,
        addresses: Addresses,
        audit: AuditTrail,
        *,
        country: str,
    ) -> None:
        self._context = context
        self._policy = policy
        self._recipients = recipients
        self._addresses = addresses
        self._audit = audit
        self._country = country

    def permit(self, recipient_id: UUID | None = None) -> None:
        scope = self._policy.manage_recipients(self._context.actor)
        if recipient_id is not None and not self._recipients.is_owned(scope, recipient_id):
            raise refusals.recipient_not_found()

    def save(self, command: SaveRecipient) -> SavedRecipient:
        scope = self._policy.manage_recipients(self._context.actor)
        self._require_own_address(scope, command.address_id)
        with telling_the_person():
            recipient = SavedRecipient(
                id=str(uuid4()),
                organisation_id=_own_organisation(scope),
                contact=RecipientSnapshot(command.name, self._phone(command.phone), command.email),
                address_id=str(command.address_id) if command.address_id else None,
            )
        try:
            self._recipients.add(recipient, self._context.now())
        except PhoneAlreadySavedError:
            raise refusals.recipient_already_saved() from None
        self._record("recipient.saved", recipient, [])
        return recipient

    def edit(self, command: EditRecipient) -> SavedRecipient:
        scope = self._policy.manage_recipients(self._context.actor)
        recipient = self._recipients.get_owned(scope, command.recipient_id)
        if recipient is None:
            raise refusals.recipient_not_found()
        if recipient.version != command.version:
            raise StaleVersion
        changes = dict(command.changes)
        with telling_the_person():
            if "phone" in changes:
                changes["phone"] = self._phone(changes["phone"])
            if changes.get("address_id") is not None:
                self._require_own_address(scope, changes["address_id"])
                changes["address_id"] = str(changes["address_id"])
            edited = recipient.edited(changes)
        try:
            self._recipients.save(edited, self._context.now())
        except PhoneAlreadySavedError:
            raise refusals.recipient_already_saved() from None
        self._record("recipient.edited", edited, sorted(changes))
        return edited

    def _phone(self, entry: PhoneEntry) -> ConfirmedPhone:
        return ConfirmedPhone.from_entries(entry.number, entry.confirmation, self._country)

    def _require_own_address(self, scope: Scope, address_id: UUID | None) -> None:
        if address_id is not None and not self._addresses.is_owned(scope, address_id):
            raise refusals.address_not_found()

    def _record(self, action: str, recipient: SavedRecipient, changed: list[str]) -> None:
        self._audit.record(
            AuditRecord(
                action,
                Subject("saved_recipient", UUID(recipient.id)),
                {"changed": changed},
                version=recipient.version,
            )
        )
