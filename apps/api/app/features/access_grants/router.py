from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.features.access_grants.commands.sending import ReplaceCode, ResendCode
from app.features.access_grants.commands.throttle import SendingThrottle
from app.features.access_grants.domain.grant import GrantPurpose, GrantStatus
from app.features.access_grants.domain.holder import HolderKind
from app.features.access_grants.ports import ReplaceReason, ResendReason
from app.features.access_grants.wiring import (
    AccessGrantTools,
    SupplyPartners,
    hand_on,
    sending,
    show_grants,
    standing,
    supply,
)
from app.shared.access import Permission
from app.shared.errors import Unauthenticated
from app.shared.http.access import requires, signed_by_a_device
from app.shared.http.dependencies import CurrentKernel, Paging, RawBody, RequestModel
from app.shared.http.looks import COUNTED_PARCEL
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import EventIntake, Latest, SignedInWrites, event_intake_from
from app.shared.limits import RateLimiter
from app.shared.ports import Subject
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork
from easylocker_rules.custody import DeviceStatus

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
    dependencies=[requires(Permission.ACCESS_GRANTS_MANAGE), COUNTED_PARCEL],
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


class CodesAsked(BaseModel):
    """`held_through` is the number of the last message the device has applied, and 0 before the
    first."""

    model_config = ConfigDict(extra="forbid")

    device_id: UUID
    held_through: Annotated[int, Field(ge=0, le=2**53 - 1, strict=True)]


class ArmedParcel(BaseModel):
    parcel_id: UUID
    tracking_number: str
    sealed_goods: str | None = Field(
        description="Null: the recipient may look inside before they give their code. Else why"
        " they may not."
    )


class ParcelThatStays(BaseModel):
    parcel_id: UUID
    tracking_number: str


class CodesForDevice(ReadView):
    device_id: UUID
    device_status: DeviceStatus = Field(description="Only an ACTIVE device is given codes.")
    batches: list[dict[str, Any]] = Field(
        description="Signed messages, oldest first, as easylocker/grant-batch/v1 fixes them. "
        "Apply them in order, then ask again with the number of the last one, until none comes."
    )
    parcels: list[ArmedParcel] = Field(
        description="What is written on the parcels that these messages arm a code for."
    )
    must_stay: list[ParcelThatStays] = Field(
        description="Every parcel this phone's holder has now that may not be handed on until it"
        " is gone from this list. The whole list each time. The reason is never said here."
    )


def current_supply(request: Request) -> SupplyPartners:
    partners: SupplyPartners = request.app.state.supply_partners
    return partners


class HandOnAsked(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: UUID
    colleague_phone: Annotated[str, Field(min_length=1, max_length=30)]
    parcel_ids: Annotated[list[UUID], Field(min_length=1, max_length=50)]


class ColleagueAsked(ReadView):
    colleague_name: str
    parcels: int


def _asked(body: bytes) -> CodesAsked | None:
    try:
        return CodesAsked.model_validate_json(body)
    except ValidationError:
        return None


def asking_device(
    kernel: CurrentKernel,
    body: RawBody,
    partners: Annotated[SupplyPartners, Depends(current_supply)],
    device_signature: Annotated[
        str | None,
        Header(
            description="Over 'easylocker/device-request/v1', a new line, 'grants', a new line "
            "and the body as it is sent, with the device's key, in lower-case hexadecimal."
        ),
    ] = None,
) -> Actor:
    """An unknown device, a wrong signature and an unreadable request get the same answer."""
    asked, signature = _asked(body), device_signature
    if asked is not None and signature is not None:
        sender = kernel.read(lambda db: partners.sender(db, asked.device_id, body, signature))
        if sender is not None:
            return sender
    raise Unauthenticated("This request is not signed by a known device.")


@router.post(
    "/device-grants",
    response_model=CodesForDevice,
    dependencies=[signed_by_a_device()],
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": CodesAsked.model_json_schema()}},
        }
    },
)
def send_codes_to_device(
    intake: Annotated[EventIntake, Depends(event_intake_from(asking_device))],
    body: RawBody,
    tools: Tools,
    partners: Annotated[SupplyPartners, Depends(current_supply)],
) -> Any:
    """What a phone or a desk needs to check codes without network: the codes of parcels on their
    way to it, or that its rider has or fetches next, and which ones to forget. Asking again
    changes nothing. A recipient's code comes only once a payment on delivery was confirmed or
    waived. `unknown_batch` means that the device names a message it was never sent."""
    asked = CodesAsked.model_validate_json(body)
    sent = supply(intake.apply, tools, partners, asked.device_id, asked.held_through)
    return intake.answer(
        {
            "device_id": asked.device_id,
            "device_status": sent.device_status.upper(),
            "batches": [batch.to_wire() for batch in sent.batches],
            "parcels": [
                {
                    "parcel_id": parcel_id,
                    "tracking_number": number,
                    "sealed_goods": sent.sealed_goods.get(parcel_id),
                }
                for parcel_id, number in sorted(sent.tracking_numbers.items())
            ],
            "must_stay": [
                {"parcel_id": parcel_id, "tracking_number": number}
                for parcel_id, number in sorted(sent.must_stay.items())
            ],
        },
        view=CodesForDevice,
    )


def handing_device(
    kernel: CurrentKernel,
    body: RawBody,
    partners: Annotated[SupplyPartners, Depends(current_supply)],
    device_signature: Annotated[
        str | None,
        Header(
            description="Over 'easylocker/device-request/v1', a new line, 'hand-on', a new line "
            "and the body as it is sent, with the device's key, in lower-case hexadecimal."
        ),
    ] = None,
) -> Actor:
    """An unknown device, a wrong signature and an unreadable request get the same answer."""
    signature = device_signature
    try:
        asked = HandOnAsked.model_validate_json(body)
    except ValidationError:
        asked = None
    if asked is not None and signature is not None:
        sender = kernel.read(
            lambda db: partners.asks_to_hand_on(db, asked.device_id, body, signature)
        )
        if sender is not None:
            return sender
    raise Unauthenticated("This request is not signed by a known device.")


@router.post(
    "/device-hand-ons",
    response_model=ColleagueAsked,
    dependencies=[signed_by_a_device()],
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": HandOnAsked.model_json_schema()}},
        }
    },
)
def ask_colleague(
    intake: Annotated[EventIntake, Depends(event_intake_from(handing_device))],
    body: RawBody,
    tools: Tools,
    limiter: Limiter,
    partners: Annotated[SupplyPartners, Depends(current_supply)],
) -> Any:
    """A rider gives parcels to a colleague of the same organisation. The colleague is sent one
    code, and how many parcels it is for. They count them and say the code. The giver's phone gets
    what it checks the code with from `/device-grants`, and records a hand-off for each parcel.
    Asking again ends the code from before. `not_a_colleague` for every other number."""
    asked = HandOnAsked.model_validate_json(body)
    SendingThrottle(limiter).count_hand_on(asked.device_id)
    name = intake.apply(
        lambda uow: hand_on(
            uow, tools, partners, asked.device_id, asked.colleague_phone, asked.parcel_ids
        )
    )
    answer = {"colleague_name": name, "parcels": len(set(asked.parcel_ids))}
    return intake.answer(answer, view=ColleagueAsked)
