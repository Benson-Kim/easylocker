from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

from app.features.identity.commands.throttle import Quota
from app.features.identity.domain.limits import REGISTRATIONS_PER_PERSON
from app.features.identity.domain.membership import Membership
from app.features.identity.domain.organisation import LegalType, Organisation, SealedTaxId
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import (
    Memberships,
    OrganisationCodes,
    Organisations,
    TaxId,
    TaxIds,
    Users,
)
from app.shared.errors import NotFound, Unauthenticated, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret
from easylocker_rules.errors import InvalidRuleInputError
from easylocker_rules.identifiers import IdentifierKind, normalise_identifier


@dataclass(frozen=True)
class SentTaxId:
    kind: IdentifierKind
    value: Secret


@dataclass(frozen=True)
class RegisterSeller:
    name: str
    legal_type: LegalType
    country: str
    phone: str
    email: str | None = None
    address: str | None = None
    tax_id: SentTaxId | None = None


@dataclass(frozen=True)
class ReviseOrganisation:
    """changes holds only the fields to change. A tax_id in it is a SentTaxId, or None."""

    organisation_id: UUID
    version: int
    changes: Mapping[str, Any]


class OrganisationCommands:
    def __init__(
        self,
        context: RequestContext,
        users: Users,
        organisations: Organisations,
        memberships: Memberships,
        tax_ids: TaxIds,
        codes: OrganisationCodes,
        audit: AuditTrail,
        policy: IdentityPolicy,
        quota: Quota,
    ) -> None:
        self._context = context
        self._users = users
        self._organisations = organisations
        self._memberships = memberships
        self._tax_ids = tax_ids
        self._codes = codes
        self._audit = audit
        self._policy = policy
        self._quota = quota

    def permit_registering(self) -> None:
        self._policy.own_account(self._context.actor)

    def permit_updating(self, organisation_id: UUID) -> None:
        scope = self._policy.update_organisation(self._context.actor)
        if self._organisations.find(scope, organisation_id) is None:
            raise NotFound("Organisation not found.")

    def register_seller(self, command: RegisterSeller) -> Organisation:
        """Whoever registers their own business becomes its administrator. A tax number that
        another organisation also gave is accepted as a claim, and only the audit trail says so."""
        actor, now = self._context.actor, self._context.now()
        if actor.id is None:
            raise Unauthenticated
        joins = not self._policy.registers_for_others(actor)
        if joins:
            self._users.hold(actor.id)
            staff = self._memberships.is_staff(actor.id)
            self._policy.join(OrganisationKind.SELLER, person_is_staff=staff)
            self._quota.spend(str(actor.id), REGISTRATIONS_PER_PERSON)
        organisation_id = uuid4()
        sealed = None
        if command.tax_id is not None:
            sealed = self._sealed(
                organisation_id, command.country, command.legal_type, command.tax_id
            )
        organisation = Organisation.register(
            organisation_id,
            OrganisationKind.SELLER,
            self._codes.new(),
            command.legal_type,
            command.name,
            command.country,
            command.phone,
            now,
            email=command.email,
            address=command.address,
            tax_id=sealed,
            registered_by=actor.id,
        )
        self._organisations.add(organisation)
        self._record("organisation.registered", organisation, self._claims(organisation))
        if joins:
            member = Membership.join(
                uuid4(), organisation.id, organisation.kind, actor.id, Role.SELLER_ADMIN, now
            )
            self._memberships.add(member)
            self._audit.record(
                AuditRecord(
                    "member.joined",
                    Subject("organisation_member", member.id),
                    member.snapshot(),
                    version=member.version,
                )
            )
        return organisation

    def revise(self, command: ReviseOrganisation) -> Organisation:
        scope = self._policy.update_organisation(self._context.actor)
        organisation = self._organisations.find_locked(scope, command.organisation_id)
        if organisation is None:
            raise NotFound("Organisation not found.")
        changes = dict(command.changes)
        if changes.get("tax_id") is not None:
            changes["tax_id"] = self._sealed(
                organisation.id, organisation.country, organisation.legal_type, changes["tax_id"]
            )
        organisation.revise(command.version, changes, self._context.now())
        self._organisations.save(scope, organisation, command.version)
        claims = self._claims(organisation) if "tax_id" in changes else {}
        self._record("organisation.revised", organisation, {"changed": sorted(changes), **claims})
        return organisation

    def _claims(self, organisation: Organisation) -> dict[str, Any]:
        return {"also_claimed": self._organisations.tax_id_is_claimed_elsewhere(organisation)}

    def _sealed(
        self, organisation_id: UUID, country: str, legal_type: LegalType, sent: SentTaxId
    ) -> SealedTaxId:
        try:
            found = normalise_identifier(country, legal_type.value, sent.kind, sent.value.reveal())
        except InvalidRuleInputError:
            found = None
        if found is None:
            raise ValidationFailed("This tax number is not valid.", code="invalid_tax_number")
        clean = TaxId(sent.kind, Secret(found.value))
        return self._tax_ids.seal(organisation_id, country, clean)

    def _record(self, action: str, organisation: Organisation, more: dict[str, Any]) -> None:
        self._audit.record(
            AuditRecord(
                action,
                Subject("organisation", organisation.id),
                {**organisation.snapshot(), **more},
                version=organisation.version,
            )
        )
