from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from app.features.identity.commands.organisations import (
    RegisterSeller,
    ReviseOrganisation,
    SentTaxId,
)
from app.features.identity.domain.organisation import LegalType, OrganisationStatus
from app.features.identity.domain.roles import OrganisationKind
from app.features.identity.router.shared import (
    CurrentIdentity,
    Email,
    Name,
    Phone,
    Version,
    kept_id,
)
from app.shared.access import Permission
from app.shared.http.access import for_anyone_signed_in, requires
from app.shared.http.dependencies import RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, replays
from app.shared.ports import Subject
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from easylocker_rules.identifiers import IdentifierKind

router = APIRouter(prefix="/organisations", tags=["organisations"])

Address = Annotated[str, Field(min_length=1, max_length=500)]


class TaxNumber(RequestModel):
    kind: IdentifierKind
    value: Annotated[SecretStr, Field(min_length=1, max_length=30)]

    def to_command(self) -> SentTaxId:
        return SentTaxId(self.kind, Secret(self.value.get_secret_value()))


class NewSeller(RequestModel):
    name: Name
    legal_type: LegalType
    country: Annotated[str, Field(pattern="^[A-Z]{2}$")] = "KE"
    phone: Phone
    email: Email | None = None
    address: Address | None = None
    tax_id: TaxNumber | None = None


class OrganisationChanges(RequestModel):
    """Fields left out keep their values. Null clears email, address and tax_id."""

    version: Version
    name: Name | None = None
    phone: Phone | None = None
    email: Email | None = None
    address: Address | None = None
    tax_id: TaxNumber | None = None

    @model_validator(mode="after")
    def require_real_changes(self) -> "OrganisationChanges":
        changed = self.model_fields_set - {"version"}
        if not changed:
            raise ValueError("send at least one field to change")
        if any(getattr(self, name) is None for name in changed & {"name", "phone"}):
            raise ValueError("name and phone cannot be null")
        return self

    def to_command(self, organisation_id: UUID) -> ReviseOrganisation:
        changes = {name: getattr(self, name) for name in self.model_fields_set - {"version"}}
        if self.tax_id is not None:
            changes["tax_id"] = self.tax_id.to_command()
        return ReviseOrganisation(organisation_id, self.version, changes)


class OrganisationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: OrganisationKind
    code: str
    legal_type: LegalType
    name: str
    tax_id_masked: str | None = Field(description="The last characters only.")
    country: str
    phone: str
    email: str | None
    address: str | None
    status: OrganisationStatus
    kyc_level: int
    version: int
    created_at: datetime
    updated_at: datetime


class OrganisationView(OrganisationItem, ReadView):
    pass


@router.post(
    "", status_code=201, response_model=OrganisationView, dependencies=[for_anyone_signed_in()]
)
@replays(Replay.rebuilt(kept_id))
def register_seller(sent: NewSeller, writes: SignedInWrites, identity: CurrentIdentity) -> Any:
    """Whoever registers their own business becomes its administrator. It starts as pending."""
    command = RegisterSeller(
        name=sent.name,
        legal_type=sent.legal_type,
        country=sent.country,
        phone=sent.phone,
        email=sent.email,
        address=sent.address,
        tax_id=sent.tax_id.to_command() if sent.tax_id else None,
    )

    def shown(uow: UnitOfWork, organisation_id: UUID) -> Any:
        queries = identity.queries(uow.session, uow.context.now())
        return queries.organisation_registered_by(uow.context.actor, organisation_id)

    def work(uow: UnitOfWork) -> Any:
        return shown(uow, identity.organisations(uow).register_seller(command).id)

    return writes.run(
        work,
        permit=lambda uow: identity.organisations(uow).permit_registering(),
        view=OrganisationView,
        status_code=201,
        reload=lambda uow, kept: shown(uow, UUID(kept["id"])),
    )


@router.get(
    "/{organisation_id}",
    response_model=OrganisationView,
    dependencies=[requires(Permission.ORGANISATIONS_READ)],
)
def read_organisation(
    organisation_id: UUID, reads: SignedInReads, identity: CurrentIdentity
) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.queries(db, reads.context.now()).organisation(actor, organisation_id),
        view=OrganisationView,
    )


@router.patch(
    "/{organisation_id}",
    response_model=OrganisationView,
    dependencies=[requires(Permission.ORGANISATIONS_UPDATE)],
)
@replays(Replay.rebuilt(kept_id))
def change_organisation(
    organisation_id: UUID,
    sent: OrganisationChanges,
    writes: SignedInWrites,
    identity: CurrentIdentity,
) -> Any:
    actor = writes.context.actor
    command = sent.to_command(organisation_id)

    def shown(uow: UnitOfWork) -> Any:
        return identity.queries(uow.session, uow.context.now()).organisation(actor, organisation_id)

    def work(uow: UnitOfWork) -> Any:
        identity.organisations(uow).revise(command)
        return shown(uow)

    return writes.run(
        work,
        permit=lambda uow: identity.organisations(uow).permit_updating(organisation_id),
        view=OrganisationView,
        latest=Latest(
            Subject("organisation", organisation_id),
            lambda db: identity.queries(db, writes.context.now()).organisation(
                actor, organisation_id
            ),
        ),
        reload=lambda uow, _: shown(uow),
    )
