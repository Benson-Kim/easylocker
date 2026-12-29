from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.features.settings.commands import ChangeSetting, SettingDecision, setting_subject
from app.features.settings.domain.request import RequestStatus
from app.features.settings.domain.scopes import Placement, SettingScope
from app.features.settings.wiring import (
    setting_commands,
    setting_queries,
    setting_request_queries,
    setting_requests,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import CurrentKernel, Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.ports import Subject
from app.shared.standing import NamesOf
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/settings", tags=["settings"])
requests_router = APIRouter(prefix="/setting-requests", tags=["settings"])

SettingName = Annotated[str, Path(max_length=80, pattern=r"^[a-z_]+\.[a-z_]+$")]
SettingValue = (
    Annotated[bool, Field(strict=True)]
    | Annotated[int, Field(strict=True)]
    | Annotated[str, Field(max_length=400)]
)
Reason = Annotated[str, Field(min_length=3, max_length=500)]
StoredValue = Annotated[bool, Field(strict=True)] | int | str


class SettingUpdate(RequestModel):
    """version is the one read for the same scope, 0 when nothing was ever set there. Name the
    organisation or the location to change the value only for it."""

    version: Annotated[int, Field(ge=0, le=2_147_483_646, strict=True)]
    value: SettingValue
    effective_from: AwareDatetime | None = None
    organisation_id: UUID | None = None
    location_id: UUID | None = None
    reason: Reason | None = Field(None, description="Kept with the change for good.")

    @model_validator(mode="after")
    def require_one_scope(self) -> "SettingUpdate":
        if self.organisation_id and self.location_id:
            raise ValueError("name an organisation or a location, not both")
        return self

    @property
    def placement(self) -> Placement:
        return Placement(self.organisation_id, self.location_id)


class SettingItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    description: str
    kind: str
    minimum: int | None
    maximum: int | None
    default: StoredValue
    allowed_scopes: list[str]
    in_use: bool = Field(description="False when nothing reads this setting yet.")
    value: StoredValue
    source: str = Field(description="default, platform, organisation or location.")
    version: int
    needs_two_people: bool = Field(
        description="A change is asked for at `/setting-requests`, and a colleague approves it."
    )


class SettingView(SettingItem, ReadView):
    pass


class SettingList(ReadView):
    items: list[SettingItem]


class SettingChangeItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    revision: int
    value: StoredValue
    effective_from: datetime
    changed_by: UUID
    created_at: datetime
    reason: str | None
    approved_by: UUID | None


class SettingChangePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[SettingChangeItem]
    next_cursor: str | None


def placement(
    organisation_id: Annotated[UUID | None, Query()] = None,
    location_id: Annotated[UUID | None, Query()] = None,
) -> Placement:
    return Placement(organisation_id, location_id)


ForPlacement = Annotated[Placement, Depends(placement)]


def narrowest(wanted: Placement) -> SettingScope:
    return wanted.narrowest_first()[0]


def permit(uow: UnitOfWork) -> None:
    setting_commands(uow).permit()


@router.get("", response_model=SettingList, dependencies=[requires(Permission.SETTINGS_READ)])
def list_settings(reads: SignedInReads, wanted: ForPlacement) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: {"items": setting_queries(session).current(actor, now, wanted)},
        view=SettingList,
    )


@router.get(
    "/{name}", response_model=SettingView, dependencies=[requires(Permission.SETTINGS_READ)]
)
def read_setting(name: SettingName, reads: SignedInReads, wanted: ForPlacement) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: setting_queries(session).one(actor, name, now, wanted), view=SettingView
    )


@router.get(
    "/{name}/history",
    response_model=SettingChangePage,
    dependencies=[requires(Permission.SETTINGS_READ)],
)
def read_setting_history(
    name: SettingName, reads: SignedInReads, wanted: ForPlacement, paging: Paging
) -> Any:
    actor, scope = reads.context.actor, narrowest(wanted)
    return reads.run(
        lambda session: setting_queries(session).history(actor, name, scope, paging),
        view=SettingChangePage,
    )


@router.put(
    "/{name}", response_model=SettingView, dependencies=[requires(Permission.SETTINGS_MANAGE)]
)
def change_setting(name: SettingName, sent: SettingUpdate, writes: SignedInWrites) -> Any:
    """Refused with `second_person_needed` for a setting with `needs_two_people`."""
    actor, now = writes.context.actor, writes.context.now()
    scope = narrowest(sent.placement)
    command = ChangeSetting(name, scope, sent.value, sent.version, sent.effective_from, sent.reason)

    def change(uow: UnitOfWork) -> Any:
        setting_commands(uow).change(command)
        return setting_queries(uow.session).one(actor, name, now, sent.placement)

    return writes.run(
        change,
        permit=permit,
        view=SettingView,
        latest=Latest(
            setting_subject(name, scope),
            lambda session: setting_queries(session).one(actor, name, now, sent.placement),
        ),
    )


class NewSettingRequest(SettingUpdate):
    """version is the setting's, as it was read for the same scope. The request holds only while
    the setting stays as it is."""

    name: Annotated[str, Field(max_length=80, pattern=r"^[a-z_]+\.[a-z_]+$")]
    reason: Reason


class RequestVersion(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class SettingRequestItem(BaseModel):
    """Two people agreed once `status` is `approved`: `requested_by` and `decided_by`."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    name: str
    organisation_id: UUID | None
    location_id: UUID | None
    value: StoredValue
    setting_version: int
    effective_from: datetime | None = Field(description="Null for at once.")
    reason: str
    status: RequestStatus
    requested_by: UUID
    requested_by_name: str | None
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_by_name: str | None
    decided_at: datetime | None


class SettingRequestView(SettingRequestItem, ReadView):
    pass


class SettingRequestPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[SettingRequestItem]
    next_cursor: str | None


def _request_as_stored(uow: UnitOfWork, request_id: UUID, names_of: NamesOf) -> Any:
    context = uow.context
    return setting_request_queries(uow.session, names_of).one(
        context.actor, request_id, context.now()
    )


def _latest_request(writes: SignedInWrites, request_id: UUID) -> Latest:
    actor, now = writes.context.actor, writes.context.now()
    return Latest(
        Subject("setting_request", request_id),
        lambda session: setting_request_queries(session, writes.names_of).one(
            actor, request_id, now
        ),
    )


@requests_router.post(
    "",
    status_code=201,
    response_model=SettingRequestView,
    dependencies=[requires(Permission.SETTINGS_MANAGE)],
)
def ask_for_setting(sent: NewSettingRequest, writes: SignedInWrites) -> Any:
    """For a setting with `needs_two_people`. Needs a sign-in of the last minutes, else
    `proof_needed`. One request for a setting can wait at a time."""
    command = ChangeSetting(
        sent.name,
        narrowest(sent.placement),
        sent.value,
        sent.version,
        sent.effective_from,
        sent.reason,
    )
    return writes.run(
        lambda uow: _request_as_stored(uow, setting_requests(uow).ask(command).id, writes.names_of),
        permit=permit,
        view=SettingRequestView,
        status_code=201,
    )


@requests_router.get(
    "", response_model=SettingRequestPage, dependencies=[requires(Permission.SETTINGS_READ)]
)
def list_setting_requests(
    reads: SignedInReads, paging: Paging, status: RequestStatus | None = None
) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: setting_request_queries(session, reads.names_of).page(
            actor, status, paging, now
        ),
        view=SettingRequestPage,
    )


@requests_router.get(
    "/{request_id}",
    response_model=SettingRequestView,
    dependencies=[requires(Permission.SETTINGS_READ)],
)
def read_setting_request(request_id: UUID, reads: SignedInReads) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: setting_request_queries(session, reads.names_of).one(
            actor, request_id, now
        ),
        view=SettingRequestView,
    )


@requests_router.post(
    "/{request_id}/approve",
    response_model=SettingRequestView,
    dependencies=[requires(Permission.SETTINGS_MANAGE)],
)
def approve_setting(
    request_id: UUID, sent: RequestVersion, writes: SignedInWrites, kernel: CurrentKernel
) -> Any:
    """Sets the value at once, or plans it. Refused for whoever asked (`second_person_needed`),
    once that person has left (`asker_left`), and without a sign-in of the last minutes
    (`proof_needed`)."""
    command = SettingDecision(request_id, sent.version)
    still_hold = kernel.still_hold
    return writes.run(
        lambda uow: _request_as_stored(
            uow, setting_requests(uow, still_hold).approve(command).id, writes.names_of
        ),
        permit=permit,
        view=SettingRequestView,
        latest=_latest_request(writes, request_id),
    )


@requests_router.post(
    "/{request_id}/decline",
    response_model=SettingRequestView,
    dependencies=[requires(Permission.SETTINGS_MANAGE)],
)
def decline_setting(request_id: UUID, sent: RequestVersion, writes: SignedInWrites) -> Any:
    """Whoever asked may take it back this way."""
    command = SettingDecision(request_id, sent.version)
    return writes.run(
        lambda uow: _request_as_stored(
            uow, setting_requests(uow).decline(command).id, writes.names_of
        ),
        permit=permit,
        view=SettingRequestView,
        latest=_latest_request(writes, request_id),
    )


ROUTERS = (router, requests_router)
