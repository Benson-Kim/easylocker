from typing import Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from app.features.identity.domain.organisation import OrganisationStatus
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.router.shared import CurrentIdentity
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView

router = APIRouter(prefix="/staff-conflicts", tags=["members"])


class OrganisationBesides(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    kind: OrganisationKind
    status: OrganisationStatus
    roles: list[Role]


class StaffConflictItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    roles: list[Role]
    organisations: list[OrganisationBesides]


class StaffConflictPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[StaffConflictItem]
    next_cursor: str | None


@router.get(
    "", response_model=StaffConflictPageView, dependencies=[requires(Permission.STAFF_MANAGE)]
)
def list_staff_conflicts(reads: SignedInReads, paging: Paging, identity: CurrentIdentity) -> Any:
    """Staff who also belong to a seller, carrier or host. This cannot begin any more, and nobody
    loses a role by themselves. End one of the two: take away the staff role, or have the
    organisation's administrator remove them."""
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.queries(db).staff_conflicts(actor, paging),
        view=StaffConflictPageView,
    )
