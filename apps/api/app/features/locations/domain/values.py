from dataclasses import dataclass
from datetime import date
from enum import Enum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.shared.errors import ValidationFailed
from easylocker_rules import ParcelSize


class LocationKind(str, Enum):
    POINT = "point"
    DESK = "desk"
    HUB = "hub"
    LOCKER = "locker"


class LocationStatus(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    OFFLINE = "offline"
    FAULT = "fault"
    DRAINING = "draining"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


DESTINATION_KINDS = frozenset({LocationKind.POINT, LocationKind.DESK, LocationKind.LOCKER})
"""A hub only moves parcels on. Nobody collects from one."""


@dataclass(frozen=True)
class Position:
    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            raise ValidationFailed("The position is not on the map.", code="invalid_position")


@dataclass(frozen=True)
class Capabilities:
    takes_counter_payment: bool = False
    checks_id: bool = False
    has_printer: bool = False
    inspection_allowed: bool = True

    def __post_init__(self) -> None:
        """Everybody may look inside before they pay. No host can switch it off, and what an
        earlier release stored or sends does not count."""
        object.__setattr__(self, "inspection_allowed", True)


@dataclass(frozen=True)
class LocationDetails:
    """What the host or operations may edit. Kind, code, owner and status are not here."""

    name: str
    address: str
    area: str
    position: Position
    timezone: str
    max_parcel: ParcelSize
    capabilities: Capabilities = Capabilities()
    landmark: str | None = None
    plus_code: str | None = None
    placement_start: date | None = None
    placement_end: date | None = None

    def __post_init__(self) -> None:
        if not (self.name.strip() and self.address.strip() and self.area.strip()):
            raise ValidationFailed("A location needs a name, an address and an area.")
        if self.placement_end and (
            not self.placement_start or self.placement_end <= self.placement_start
        ):
            raise ValidationFailed(
                "The placement must end after it starts.", code="invalid_placement"
            )
        zone_named(self.timezone)


def zone_named(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise ValidationFailed(
            "That time zone is not known. Use a name such as Africa/Nairobi.",
            code="unknown_timezone",
        ) from None
