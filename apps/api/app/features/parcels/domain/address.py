from dataclasses import dataclass, field

from app.features.parcels.domain.errors import InvalidParcelDataError
from app.features.parcels.domain.values import require_text


@dataclass(frozen=True)
class Pin:
    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            raise InvalidParcelDataError("a map pin is outside the world")


@dataclass(frozen=True)
class Address:
    """Never edited: a parcel keeps the address it was booked to. A correction is a new one."""

    id: str
    organisation_id: str
    text: str = field(repr=False)
    landmark: str | None = field(default=None, repr=False)
    area: str | None = field(default=None, repr=False)
    pin: Pin | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        require_text(self.id, "an address id")
        require_text(self.text, "the address")
        if self.area is not None:
            require_text(self.area, "the area")
