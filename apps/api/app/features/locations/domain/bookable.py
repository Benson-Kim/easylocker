from dataclasses import dataclass
from uuid import UUID

from app.features.locations.domain.values import LocationKind
from app.shared.money import Money
from easylocker_rules import ParcelSize


@dataclass(frozen=True)
class HandlingTerms:
    """The terms in force. version changes whenever they do."""

    id: UUID
    version: int
    commission: Money
    max_hold_days: int


@dataclass(frozen=True)
class BookableLocation:
    id: UUID
    organisation_id: UUID
    kind: LocationKind
    name: str
    area: str
    timezone: str
    max_parcel: ParcelSize
    accepts_parcels: bool
    """The location is active and its terms are in force. It says nothing about free space."""
    terms: HandlingTerms | None
