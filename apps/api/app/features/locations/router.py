from collections.abc import Callable
from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.features.locations.commands import (
    ActivationDecision,
    ChangeLocation,
    LocationCommands,
    LocationStep,
    RegisterLocation,
    RequestActivation,
    SetOpeningHours,
    SetPointTerms,
)
from app.features.locations.domain.activation import RequestStatus
from app.features.locations.domain.schedule import (
    MAX_EXCEPTIONS,
    MAX_WEEKLY,
    DayException,
    Hours,
    Schedule,
    WeekdayHours,
)
from app.features.locations.domain.terms import (
    MOST_HOLD_DAYS,
    MOST_PARCELS,
    AgreedTerms,
    PointTerms,
)
from app.features.locations.domain.values import (
    Capabilities,
    LocationDetails,
    LocationKind,
    LocationStatus,
    Position,
)
from app.features.locations.queries import LocationFilter
from app.features.locations.wiring import (
    activation_request_queries,
    interim_activation,
    location_commands,
    location_queries,
)
from app.shared.access import Permission
from app.shared.areas import AREAS
from app.shared.http.access import for_anyone_signed_in, requires
from app.shared.http.dependencies import CurrentKernel, Paging, RequestModel
from app.shared.http.parcel_size import FitsParcel, Size
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Permit, Replay, SignedInWrites, Writes, replays
from app.shared.money import Money
from app.shared.ports import Subject
from app.shared.request_context import Actor
from app.shared.standing import StillHold, nobody_known
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/locations", tags=["locations"])
areas_router = APIRouter(prefix="/areas", tags=["locations"])
requests_router = APIRouter(prefix="/activation-requests", tags=["locations"])

Reason = Annotated[str, Field(min_length=1, max_length=1000)]
Line = Annotated[str, Field(min_length=1, max_length=200)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
LocationCode = Annotated[str, Field(min_length=2, max_length=20, pattern=r"^[A-Z0-9-]+$")]
Zone = Annotated[str, Field(min_length=3, max_length=60, pattern=r"^[A-Za-z0-9_+/-]+$")]
Amount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]


class PositionModel(RequestModel):
    model_config = ConfigDict(from_attributes=True)

    latitude: Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
    longitude: Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]


class CapabilitiesModel(RequestModel):
    model_config = ConfigDict(from_attributes=True)

    takes_counter_payment: bool = False
    checks_id: bool = False
    has_printer: bool = False
    inspection_allowed: bool = Field(
        default=True, description="Always true. What is sent is not used."
    )


class NewLocation(RequestModel):
    """host_organisation_id is for staff who register a location for its host."""

    kind: LocationKind
    location_code: LocationCode
    name: Line
    address: Line
    area: Line
    position: PositionModel
    timezone: Zone
    max_parcel: Size
    capabilities: CapabilitiesModel = CapabilitiesModel()
    landmark: Line | None = None
    plus_code: Annotated[str, Field(max_length=20)] | None = None
    placement_start: date | None = None
    placement_end: date | None = None
    host_organisation_id: UUID | None = None

    def details(self) -> LocationDetails:
        return LocationDetails(
            name=self.name,
            address=self.address,
            area=self.area,
            position=Position(**self.position.model_dump()),
            timezone=self.timezone,
            max_parcel=self.max_parcel.to_rule(),
            capabilities=Capabilities(**self.capabilities.model_dump()),
            landmark=self.landmark,
            plus_code=self.plus_code,
            placement_start=self.placement_start,
            placement_end=self.placement_end,
        )


CLEARABLE = frozenset({"landmark", "plus_code", "placement_start", "placement_end"})


class LocationChanges(RequestModel):
    """Only the fields that are sent change. The kind and the code never do."""

    version: Version
    name: Line | None = None
    address: Line | None = None
    area: Line | None = None
    position: PositionModel | None = None
    timezone: Zone | None = None
    max_parcel: Size | None = None
    capabilities: CapabilitiesModel | None = None
    landmark: Line | None = None
    plus_code: Annotated[str, Field(max_length=20)] | None = None
    placement_start: date | None = None
    placement_end: date | None = None

    @model_validator(mode="after")
    def require_real_changes(self) -> "LocationChanges":
        changed = self.model_fields_set - {"version"}
        if not changed:
            raise ValueError("send at least one field to change")
        if any(getattr(self, name) is None for name in changed - CLEARABLE):
            raise ValueError("this field cannot be cleared")
        return self

    def changes(self) -> dict[str, Any]:
        sent = {name: getattr(self, name) for name in self.model_fields_set - {"version"}}
        if self.position:
            sent["position"] = Position(**self.position.model_dump())
        if self.max_parcel:
            sent["max_parcel"] = self.max_parcel.to_rule()
        if self.capabilities:
            sent["capabilities"] = Capabilities(**self.capabilities.model_dump())
        return sent


class LocationVersion(RequestModel):
    version: Version


class ActivationReason(LocationVersion):
    """version is the location's. The request holds only while the location stays as it is."""

    reason: Reason


class HoursModel(RequestModel):
    """Local times. closes 00:00 is the end of the day."""

    opens: time
    closes: time

    @field_validator("opens", "closes")
    @classmethod
    def require_whole_minutes(cls, value: time) -> time:
        if value.tzinfo or value.second or value.microsecond:
            raise ValueError("send a local time in hours and minutes")
        return value


class WeekdayHoursModel(HoursModel):
    weekday: Annotated[int, Field(ge=0, le=6, strict=True, description="0 is Monday.")]


class DayExceptionModel(RequestModel):
    """Replaces the usual hours of one date. Without hours the location is closed."""

    on_date: date
    hours: HoursModel | None = None


class ScheduleReplacement(RequestModel):
    version: Version
    weekly: Annotated[list[WeekdayHoursModel], Field(max_length=MAX_WEEKLY)]
    exceptions: Annotated[list[DayExceptionModel], Field(max_length=MAX_EXCEPTIONS)]

    def schedule(self) -> Schedule:
        return Schedule(
            tuple(
                WeekdayHours(item.weekday, Hours(item.opens, item.closes)) for item in self.weekly
            ),
            tuple(
                DayException(
                    item.on_date,
                    Hours(item.hours.opens, item.hours.closes) if item.hours else None,
                )
                for item in self.exceptions
            ),
        )


class TermsVersion(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class TermsReplacement(RequestModel):
    """version is 0 when the location has no terms yet."""

    version: Annotated[int, Field(ge=0, le=2_147_483_646, strict=True)]
    commission_per_parcel: Amount
    currency: Currency
    max_parcels: Annotated[int, Field(ge=1, le=MOST_PARCELS, strict=True)]
    max_hold_days: Annotated[int, Field(ge=1, le=MOST_HOLD_DAYS, strict=True)]
    effective_from: date

    def agreed(self) -> AgreedTerms:
        return AgreedTerms(
            Money(self.commission_per_parcel, self.currency),
            self.max_parcels,
            self.max_hold_days,
            self.effective_from,
        )


class LocationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    kind: LocationKind
    location_code: str = Field(validation_alias="code")
    name: str
    address: str
    landmark: str | None
    area: str
    position: PositionModel
    plus_code: str | None
    timezone: str
    status: LocationStatus
    capabilities: CapabilitiesModel
    max_parcel: Size
    placement_start: date | None
    placement_end: date | None
    last_contact_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class LocationView(LocationItem, ReadView):
    pass


class LocationPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[LocationItem]
    next_cursor: str | None


class HoursItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    opens: time
    closes: time


class WeekdayHoursItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekday: int
    hours: HoursItem


class DayExceptionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    on_date: date
    hours: HoursItem | None


class ScheduleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekly: list[WeekdayHoursItem]
    exceptions: list[DayExceptionItem]


class ScheduleView(ReadView):
    """version is the location's."""

    version: int
    schedule: ScheduleItem


class MoneyItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    amount: Decimal
    currency: str


class AgreedTermsItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    commission: MoneyItem
    max_parcels: int
    max_hold_days: int
    effective_from: date


class NextTermsItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agreed: AgreedTermsItem
    proposed_by: UUID
    approved_by: UUID | None


class PointTermsView(ReadView):
    id: UUID
    location_id: UUID
    version: int
    agreed: AgreedTermsItem
    next: NextTermsItem | None = Field(
        description="What was proposed. It starts on its day once a second person approved it."
    )


class ActivationRequestItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    location_id: UUID
    location_name: str
    waived: list[str] = Field(description="The records that are missing.")
    reason: str
    status: RequestStatus
    still_applies: bool = Field(description="False once decided, or once the location changed.")
    requested_by: UUID
    created_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None


class ActivationRequestView(ActivationRequestItem, ReadView):
    pass


class ActivationRequestPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[ActivationRequestItem]
    next_cursor: str | None


class AreaItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    town: str


class AreaList(ReadView):
    items: list[AreaItem]


def location_filter(
    fits: FitsParcel,
    kind: LocationKind | None = None,
    status: LocationStatus | None = None,
    area: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    open_now: bool = False,
) -> LocationFilter:
    return LocationFilter(kind, status, area, fits, open_now)


def latest_location(actor: Actor, location_id: UUID) -> Latest:
    return Latest(
        Subject("location", location_id),
        lambda session: location_queries(session).one(actor, location_id),
    )


def latest_schedule(actor: Actor, location_id: UUID) -> Latest:
    return Latest(
        Subject("location", location_id),
        lambda session: location_queries(session).schedule(actor, location_id),
    )


def may_manage(location_id: UUID) -> Permit:
    return lambda uow: location_commands(uow).permit_manage(location_id)


def may_activate(location_id: UUID) -> Permit:
    return lambda uow: location_commands(uow).permit_activate(location_id)


def may_maintain(location_id: UUID) -> Permit:
    return lambda uow: location_commands(uow).permit_maintain(location_id)


def as_stored(uow: UnitOfWork, location_id: UUID) -> Any:
    return location_queries(uow.session).one(uow.context.actor, location_id)


reloaded = Replay.rebuilt(
    keep=lambda location: {"location_id": str(location.id)},
    load=lambda uow, kept: as_stored(uow, UUID(kept["location_id"])),
)
"""An address is not kept with the idempotency record. A repeat reads the location again."""


@router.post(
    "",
    status_code=201,
    response_model=LocationView,
    dependencies=[requires(Permission.LOCATIONS_MANAGE)],
)
@replays(reloaded)
def register_location(sent: NewLocation, writes: SignedInWrites) -> Any:
    command = RegisterLocation(
        sent.kind, sent.location_code, sent.details(), sent.host_organisation_id
    )
    return writes.run(
        lambda uow: as_stored(uow, location_commands(uow).register(command).id),
        permit=lambda uow: location_commands(uow).permit_register(),
        view=LocationView,
        status_code=201,
    )


@router.get("", response_model=LocationPage, dependencies=[requires(Permission.LOCATIONS_READ)])
def list_locations(
    reads: SignedInReads,
    paging: Paging,
    wanted: Annotated[LocationFilter, Depends(location_filter)],
) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: location_queries(session).page(actor, wanted, paging, now),
        view=LocationPage,
    )


@router.get(
    "/{location_id}",
    response_model=LocationView,
    dependencies=[requires(Permission.LOCATIONS_READ)],
)
def read_location(location_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: location_queries(session).one(actor, location_id), view=LocationView
    )


@router.patch(
    "/{location_id}",
    response_model=LocationView,
    dependencies=[requires(Permission.LOCATIONS_MANAGE)],
)
@replays(reloaded)
def change_location(location_id: UUID, sent: LocationChanges, writes: SignedInWrites) -> Any:
    command = ChangeLocation(location_id, sent.version, sent.changes())
    return writes.run(
        lambda uow: as_stored(uow, location_commands(uow).change(command).id),
        permit=may_manage(location_id),
        view=LocationView,
        latest=latest_location(writes.context.actor, location_id),
    )


@router.get(
    "/{location_id}/opening-hours",
    response_model=ScheduleView,
    dependencies=[requires(Permission.LOCATIONS_READ)],
)
def read_opening_hours(location_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: location_queries(session).schedule(actor, location_id), view=ScheduleView
    )


@router.put(
    "/{location_id}/opening-hours",
    response_model=ScheduleView,
    dependencies=[requires(Permission.LOCATIONS_MANAGE)],
)
def replace_opening_hours(
    location_id: UUID, sent: ScheduleReplacement, writes: SignedInWrites
) -> Any:
    actor = writes.context.actor
    command = SetOpeningHours(location_id, sent.version, sent.schedule())

    def replace(uow: UnitOfWork) -> Any:
        location_commands(uow).set_opening_hours(command)
        return location_queries(uow.session).schedule(actor, location_id)

    return writes.run(
        replace,
        permit=may_manage(location_id),
        view=ScheduleView,
        latest=latest_schedule(actor, location_id),
    )


@router.get(
    "/{location_id}/terms",
    response_model=PointTermsView,
    dependencies=[requires(Permission.LOCATIONS_READ)],
)
def read_terms(location_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: location_queries(session).terms(actor, location_id), view=PointTermsView
    )


@router.put(
    "/{location_id}/terms",
    response_model=PointTermsView,
    dependencies=[requires(Permission.POINT_TERMS_MANAGE)],
)
def replace_terms(location_id: UUID, sent: TermsReplacement, writes: SignedInWrites) -> Any:
    """Before a location opens, these are its terms at once. Later they are only proposed, as
    `next`, until somebody else approves them. Terms that are worse for the shop start
    `points.terms_notice_days` after that at the earliest, else `terms_notice_too_short`. A new
    proposal takes the place of the one before."""
    actor = writes.context.actor
    command = SetPointTerms(location_id, sent.version, sent.agreed())
    return writes.run(
        lambda uow: location_commands(uow).set_terms(command),
        permit=lambda uow: location_commands(uow).permit_terms(location_id),
        view=PointTermsView,
        latest=Latest(
            Subject("point_terms", location_id),
            lambda session: location_queries(session).terms(actor, location_id),
        ),
    )


def _change_terms(
    location_id: UUID,
    writes: Writes,
    change: Callable[[LocationCommands], PointTerms],
    still_hold: StillHold = nobody_known,
) -> Any:
    actor = writes.context.actor
    return writes.run(
        lambda uow: change(location_commands(uow, still_hold=still_hold)),
        permit=lambda uow: location_commands(uow).permit_terms(location_id),
        view=PointTermsView,
        latest=Latest(
            Subject("point_terms", location_id),
            lambda session: location_queries(session).terms(actor, location_id),
        ),
    )


@router.post(
    "/{location_id}/terms/approve",
    response_model=PointTermsView,
    dependencies=[requires(Permission.POINT_TERMS_MANAGE)],
)
def approve_terms(
    location_id: UUID, sent: TermsVersion, writes: SignedInWrites, kernel: CurrentKernel
) -> Any:
    """Never by whoever proposed them (`second_person_needed`), and not once that person has left
    (`asker_left`). The people of the shop are told."""
    step = LocationStep(location_id, sent.version)
    return _change_terms(location_id, writes, lambda it: it.approve_terms(step), kernel.still_hold)


@router.post(
    "/{location_id}/terms/withdraw",
    response_model=PointTermsView,
    dependencies=[requires(Permission.POINT_TERMS_MANAGE)],
)
def withdraw_terms(location_id: UUID, sent: TermsVersion, writes: SignedInWrites) -> Any:
    """The terms in force stay as they are."""
    step = LocationStep(location_id, sent.version)
    return _change_terms(location_id, writes, lambda it: it.withdraw_terms(step))


@router.post(
    "/{location_id}/activate",
    response_model=LocationView,
    dependencies=[requires(Permission.LOCATIONS_ACTIVATE)],
)
@replays(reloaded)
def activate_location(location_id: UUID, sent: LocationVersion, writes: SignedInWrites) -> Any:
    command = LocationStep(location_id, sent.version)
    return writes.run(
        lambda uow: as_stored(uow, location_commands(uow).activate(command).id),
        permit=may_activate(location_id),
        view=LocationView,
        latest=latest_location(writes.context.actor, location_id),
    )


@router.post(
    "/{location_id}/report-fault",
    response_model=LocationView,
    dependencies=[requires(Permission.LOCATIONS_MAINTAIN)],
)
@replays(reloaded)
def report_fault(location_id: UUID, sent: LocationVersion, writes: SignedInWrites) -> Any:
    command = LocationStep(location_id, sent.version)
    return writes.run(
        lambda uow: as_stored(uow, location_commands(uow).report_fault(command).id),
        permit=may_maintain(location_id),
        view=LocationView,
        latest=latest_location(writes.context.actor, location_id),
    )


@router.post(
    "/{location_id}/clear-fault",
    response_model=LocationView,
    dependencies=[requires(Permission.LOCATIONS_MAINTAIN)],
)
@replays(reloaded)
def clear_fault(location_id: UUID, sent: LocationVersion, writes: SignedInWrites) -> Any:
    command = LocationStep(location_id, sent.version)
    return writes.run(
        lambda uow: as_stored(uow, location_commands(uow).clear_fault(command).id),
        permit=may_maintain(location_id),
        view=LocationView,
        latest=latest_location(writes.context.actor, location_id),
    )


def request_as_stored(uow: UnitOfWork, request_id: UUID) -> Any:
    return activation_request_queries(uow.session).one(uow.context.actor, request_id)


@router.post(
    "/{location_id}/activation-requests",
    status_code=201,
    response_model=ActivationRequestView,
    dependencies=[requires(Permission.LOCATIONS_ACTIVATE)],
)
def request_activation(location_id: UUID, sent: ActivationReason, writes: SignedInWrites) -> Any:
    """Asks to open a location whose contract, compliance or device is not on record. Someone
    else has to approve it."""
    command = RequestActivation(location_id, sent.version, sent.reason)
    return writes.run(
        lambda uow: request_as_stored(uow, interim_activation(uow).ask(command).id),
        permit=lambda uow: interim_activation(uow).permit_ask(location_id),
        view=ActivationRequestView,
        status_code=201,
    )


@requests_router.get(
    "",
    response_model=ActivationRequestPage,
    dependencies=[requires(Permission.LOCATIONS_ACTIVATE)],
)
def list_activation_requests(
    reads: SignedInReads,
    paging: Paging,
    status: RequestStatus | None = None,
    location_id: UUID | None = None,
) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: activation_request_queries(session).page(
            actor, status, location_id, paging
        ),
        view=ActivationRequestPage,
    )


@requests_router.get(
    "/{request_id}",
    response_model=ActivationRequestView,
    dependencies=[requires(Permission.LOCATIONS_ACTIVATE)],
)
def read_activation_request(request_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: activation_request_queries(session).one(actor, request_id),
        view=ActivationRequestView,
    )


def latest_request(actor: Actor, request_id: UUID) -> Latest:
    return Latest(
        Subject("location_activation_request", request_id),
        lambda session: activation_request_queries(session).one(actor, request_id),
    )


@requests_router.post(
    "/{request_id}/approve",
    response_model=ActivationRequestView,
    dependencies=[requires(Permission.LOCATIONS_ACTIVATE)],
)
def approve_activation(
    request_id: UUID, sent: LocationVersion, writes: SignedInWrites, kernel: CurrentKernel
) -> Any:
    """Refused for whoever asked (`second_person_needed`), and once that person has left
    (`asker_left`)."""
    command = ActivationDecision(request_id, sent.version)
    still_hold = kernel.still_hold
    return writes.run(
        lambda uow: request_as_stored(
            uow, interim_activation(uow, still_hold=still_hold).approve(command).id
        ),
        permit=lambda uow: interim_activation(uow).permit_decide(request_id),
        view=ActivationRequestView,
        latest=latest_request(writes.context.actor, request_id),
    )


@requests_router.post(
    "/{request_id}/decline",
    response_model=ActivationRequestView,
    dependencies=[requires(Permission.LOCATIONS_ACTIVATE)],
)
def decline_activation(request_id: UUID, sent: LocationVersion, writes: SignedInWrites) -> Any:
    command = ActivationDecision(request_id, sent.version)
    return writes.run(
        lambda uow: request_as_stored(uow, interim_activation(uow).decline(command).id),
        permit=lambda uow: interim_activation(uow).permit_decide(request_id),
        view=ActivationRequestView,
        latest=latest_request(writes.context.actor, request_id),
    )


@areas_router.get("", response_model=AreaList, dependencies=[for_anyone_signed_in()])
def list_areas(reads: SignedInReads) -> Any:
    """The areas a quote and a collection address are checked against."""
    known = sorted(AREAS.values(), key=lambda area: (area.town, area.name))
    return reads.run(lambda session: {"items": known}, view=AreaList)


ROUTERS = (router, requests_router, areas_router)
