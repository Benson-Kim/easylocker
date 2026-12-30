from dataclasses import dataclass
from uuid import UUID

from app.features.locations.commands.readiness import local_date
from app.features.locations.ports import Locations, Permits, TermsOfLocations
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from easylocker_rules import ParcelSize


@dataclass(frozen=True)
class LocationSpace:
    """What bounds the parcels at a location. max_parcels is None without terms in force.
    has_a_permit is asked for parcels that nobody has booked yet."""

    location_id: UUID
    organisation_id: UUID
    accepts_new_parcels: bool
    has_a_permit: bool
    max_parcels: int | None
    max_parcel: ParcelSize


class LocationSpaces:
    """For the capacity feature, inside its own transaction. It reaches every organisation's
    locations, because a parcel is held at someone else's. Whoever books or moves the parcel has
    been authorised for that before."""

    def __init__(
        self,
        context: RequestContext,
        locations: Locations,
        terms: TermsOfLocations,
        permits: Permits,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._locations = locations
        self._terms = terms
        self._permits = permits
        self._audit = audit

    def lock(self, location_id: UUID) -> LocationSpace | None:
        location = self._locations.find_locked(Scope.all_organisations(), location_id)
        if location is None:
            return None
        terms = self._terms.of(location_id)
        today = local_date(self._context, location)
        in_force = terms is not None and terms.in_force(today)
        return LocationSpace(
            location_id=location.id,
            organisation_id=location.organisation_id,
            accepts_new_parcels=location.accepts_new_parcels,
            has_a_permit=self._permits.covers(location.id, self._context.now()),
            max_parcels=terms.agreed.max_parcels if terms and in_force else None,
            max_parcel=location.details.max_parcel,
        )

    def close_if_drained(self, location_id: UUID, parcels_inside: int) -> bool:
        """Call it with the location locked. True when the last parcel has left a location that
        was being emptied."""
        location = self._locations.find_locked(Scope.all_organisations(), location_id)
        if location is None or not location.closes_when_empty or parcels_inside:
            return False
        before = location.version
        location.close_when_empty(parcels_inside, self._context.now())
        self._locations.save(Scope.all_organisations(), location, before)
        self._audit.record(
            AuditRecord(
                "location.closed",
                Subject("location", location.id),
                location.snapshot(),
                version=location.version,
            )
        )
        return True
