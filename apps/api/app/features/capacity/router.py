from datetime import datetime, time
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.features.capacity.commands import DrainLocation
from app.features.capacity.domain.hold import HoldKind
from app.features.capacity.wiring import capacity_queries, destination_queries, drain_locations
from app.features.locations.queries import LocationFilter, LocationKind, LocationStatus, Near
from app.shared.access import Permission
from app.shared.errors import ValidationFailed
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.parcel_size import FitsParcel, Size
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["capacity"])

DEFAULT_RADIUS_M = 5_000
LARGEST_RADIUS_M = 100_000


class LocationVersion(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class OccupancyView(ReadView):
    location_id: UUID
    status: LocationStatus
    version: int
    max_parcels: int | None
    reserved: int
    occupied: int
    evidence: int


class HoldItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parcel_id: UUID
    kind: HoldKind
    expires_at: datetime | None
    created_at: datetime


class HoldPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[HoldItem]
    next_cursor: str | None


class DestinationPosition(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    latitude: float
    longitude: float


class DestinationHours(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    opens: time
    closes: time


class DestinationWeekday(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekday: int = Field(description="0 is Monday.")
    hours: DestinationHours


class DestinationSchedule(BaseModel):
    """The usual week. open_now also takes exceptions into account."""

    model_config = ConfigDict(from_attributes=True)

    weekly: list[DestinationWeekday]


class DestinationCapabilities(BaseModel):
    takes_counter_payment: bool
    checks_id: bool
    has_printer: bool
    inspection_allowed: bool


class DestinationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: LocationKind
    name: str
    area: str
    address: str
    landmark: str | None
    position: DestinationPosition
    timezone: str
    capabilities: DestinationCapabilities
    max_parcel: Size
    open_now: bool
    schedule: DestinationSchedule
    distance_m: int | None = Field(description="From the position asked about.")


class DestinationList(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[DestinationItem]
    next_cursor: str | None


def near(
    latitude: Annotated[float | None, Query(ge=-90, le=90, allow_inf_nan=False)] = None,
    longitude: Annotated[float | None, Query(ge=-180, le=180, allow_inf_nan=False)] = None,
    radius_m: Annotated[int, Query(ge=1, le=LARGEST_RADIUS_M)] = DEFAULT_RADIUS_M,
) -> Near | None:
    if latitude is None and longitude is None:
        return None
    if latitude is None or longitude is None:
        raise ValidationFailed("Send both the latitude and the longitude.", code="half_position")
    return Near(latitude, longitude, radius_m)


def destination_filter(
    fits: FitsParcel,
    kind: LocationKind | None = None,
    area: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    open_now: bool = False,
) -> LocationFilter:
    return LocationFilter(kind=kind, area=area, fits=fits, open_now=open_now)


@router.get(
    "/destinations",
    response_model=DestinationList,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def list_destinations(
    reads: SignedInReads,
    paging: Paging,
    wanted: Annotated[LocationFilter, Depends(destination_filter)],
    position: Annotated[Near | None, Depends(near)],
) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: destination_queries(session).page(actor, wanted, position, paging, now),
        view=DestinationList,
    )


@router.get(
    "/locations/{location_id}/occupancy",
    response_model=OccupancyView,
    dependencies=[requires(Permission.LOCATIONS_READ)],
)
def read_occupancy(location_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: capacity_queries(session).occupancy(actor, location_id),
        view=OccupancyView,
    )


@router.get(
    "/locations/{location_id}/holds",
    response_model=HoldPage,
    dependencies=[requires(Permission.LOCATIONS_READ)],
)
def list_holds(location_id: UUID, reads: SignedInReads, paging: Paging) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: capacity_queries(session).holds(actor, location_id, paging), view=HoldPage
    )


@router.post(
    "/locations/{location_id}/drain",
    response_model=OccupancyView,
    dependencies=[requires(Permission.LOCATIONS_OPERATE)],
)
def drain_location(location_id: UUID, sent: LocationVersion, writes: SignedInWrites) -> Any:
    actor = writes.context.actor
    command = DrainLocation(location_id, sent.version)

    def drain(uow: UnitOfWork) -> Any:
        drain_locations(uow).drain(command)
        return capacity_queries(uow.session).occupancy(actor, location_id)

    return writes.run(
        drain,
        permit=lambda uow: drain_locations(uow).permit(location_id),
        view=OccupancyView,
        latest=Latest(
            Subject("location", location_id),
            lambda session: capacity_queries(session).occupancy(actor, location_id),
        ),
    )
