from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.access_grants.commands.sending import ReplaceCode, ResendCode
from app.features.access_grants.domain.grant import GrantPurpose, GrantStatus
from app.features.access_grants.domain.holder import HolderKind
from app.features.access_grants.ports import ReplaceReason, ResendReason
from app.features.access_grants.wiring import AccessGrantTools, sending, show_grants, standing
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.limits import RateLimiter
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["access grants"])


def current_tools(request: Request) -> AccessGrantTools:
    tools: AccessGrantTools = request.app.state.access_grant_tools
    return tools


def current_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


Tools = Annotated[AccessGrantTools, Depends(current_tools)]
Limiter = Annotated[RateLimiter, Depends(current_limiter)]


class GrantItem(BaseModel):
    """`held_by` says who receives the code. The code itself is never shown to anyone here."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parcel_id: UUID
    leg_id: UUID | None
    purpose: GrantPurpose
    held_by: HolderKind
    status: GrantStatus
    version: int
    generation: int = Field(description="Counts the codes made for this hand-off.")
    wrong_tries: int
    wrong_tries_allowed: int
    expires_at: datetime
    created_at: datetime


class GrantPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[GrantItem]
    next_cursor: str | None


class SentToSeller(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    expires_at: datetime


class ResendRequest(RequestModel):
    reason: ResendReason


class ReplaceRequest(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
    reason: ReplaceReason
    person_checked: bool = Field(
        default=False,
        description="Whoever asks confirms that they checked who the code is for. Needed once"
        " grants.max_codes codes of the hand-off had a wrong try.",
    )
    approval_id: UUID | None = Field(
        default=None,
        description="An approval of kind extra_code for this code. Needed as well above the"
        " declared value in grants.second_person_above_value.",
    )


@router.get(
    "/parcels/{parcel_id}/access-grants",
    response_model=GrantPage,
    dependencies=[requires(Permission.ACCESS_GRANTS_MANAGE)],
)
def list_grants(parcel_id: UUID, reads: SignedInReads, paging: Paging) -> Any:
    """Newest first."""
    return reads.run_recorded(lambda uow: show_grants(uow, parcel_id, paging), view=GrantPage)


@router.post(
    "/access-grants/{grant_id}/resend",
    response_model=GrantItem,
    dependencies=[requires(Permission.ACCESS_GRANTS_MANAGE)],
)
def resend(
    grant_id: UUID, sent: ResendRequest, writes: SignedInWrites, tools: Tools, limiter: Limiter
) -> Any:
    """Sends the same code to the party that holds it."""
    command = ResendCode(grant_id, sent.reason)

    def work(uow: UnitOfWork) -> Any:
        sending(uow, tools, limiter).resend(command)
        return standing(uow.session, grant_id, uow.context.now())

    return writes.run(
        work,
        permit=lambda uow: sending(uow, tools, limiter).permit_managing(),
        view=GrantItem,
    )


@router.post(
    "/access-grants/{grant_id}/replace",
    status_code=201,
    response_model=GrantItem,
    dependencies=[requires(Permission.ACCESS_GRANTS_MANAGE)],
)
def replace(
    grant_id: UUID, sent: ReplaceRequest, writes: SignedInWrites, tools: Tools, limiter: Limiter
) -> Any:
    """Makes a new code and sends it to the party that holds it. The old one stops working.
    Answers with the new grant. A device that is offline may accept the old code until it hears
    of this. Past the limit the answer is `too_many_codes` until the person was checked, and
    `second_person_needed` when two people have to agree."""
    command = ReplaceCode(
        grant_id, sent.version, sent.reason, sent.person_checked, sent.approval_id
    )

    def work(uow: UnitOfWork) -> Any:
        successor = sending(uow, tools, limiter).replace(command)
        return standing(uow.session, successor.grant.id, uow.context.now())

    now = writes.context.now()
    return writes.run(
        work,
        permit=lambda uow: sending(uow, tools, limiter).permit_managing(),
        view=GrantItem,
        status_code=201,
        latest=Latest(
            Subject("access_grant", grant_id),
            lambda session: standing(session, grant_id, now),
        ),
    )


@router.post(
    "/parcels/{parcel_id}/collect-code/resend",
    response_model=SentToSeller,
    dependencies=[requires(Permission.ACCESS_GRANTS_RESEND_OWN)],
)
def resend_collect_code(
    parcel_id: UUID, writes: SignedInWrites, tools: Tools, limiter: Limiter
) -> Any:
    """Sends the seller their own code for the rider who collects. No other code can be asked
    for here: the recipient's goes to the recipient."""

    def work(uow: UnitOfWork) -> Any:
        stored = sending(uow, tools, limiter).resend_collect_code(parcel_id)
        return {"parcel_id": parcel_id, "expires_at": stored.grant.validity.expires_at}

    return writes.run(
        work,
        permit=lambda uow: sending(uow, tools, limiter).permit_resending_own(),
        view=SentToSeller,
    )
