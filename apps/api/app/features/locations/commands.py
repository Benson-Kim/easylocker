from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import Schedule
from app.features.locations.domain.terms import AgreedTerms, PointTerms
from app.features.locations.domain.values import LocationDetails, LocationKind, zone_named
from app.features.locations.policy import LocationPolicy
from app.features.locations.ports import (
    ActivationRequirements,
    Locations,
    Schedules,
    TermsOfLocations,
)
from app.shared.errors import NotFound, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from easylocker_rules import ParcelSize


@dataclass(frozen=True)
class RegisterLocation:
    kind: LocationKind
    code: str
    details: LocationDetails
    host_organisation_id: UUID | None = None


@dataclass(frozen=True)
class ChangeLocation:
    """changes holds only the details that were sent."""

    location_id: UUID
    version: int
    changes: Mapping[str, Any]


@dataclass(frozen=True)
class SetOpeningHours:
    location_id: UUID
    version: int
    schedule: Schedule


@dataclass(frozen=True)
class SetPointTerms:
    """version is 0 when the location has no terms yet."""

    location_id: UUID
    version: int
    agreed: AgreedTerms


@dataclass(frozen=True)
class LocationStep:
    location_id: UUID
    version: int


def _missing() -> NotFound:
    return NotFound("Location not found.")


def _subject(location: Location) -> Subject:
    return Subject("location", location.id)


class LocationCommands:
    def __init__(
        self,
        context: RequestContext,
        locations: Locations,
        schedules: Schedules,
        terms: TermsOfLocations,
        requirements: ActivationRequirements,
        audit: AuditTrail,
        policy: LocationPolicy,
    ) -> None:
        self._context = context
        self._locations = locations
        self._schedules = schedules
        self._terms = terms
        self._requirements = requirements
        self._audit = audit
        self._policy = policy

    def permit_register(self) -> None:
        self._policy.manage(self._context.actor)

    def permit_manage(self, location_id: UUID) -> None:
        self._require(self._policy.manage(self._context.actor), location_id)

    def permit_operate(self, location_id: UUID) -> None:
        self._require(self._policy.operate(self._context.actor), location_id)

    def permit_maintain(self, location_id: UUID) -> None:
        self._require(self._policy.maintain(self._context.actor), location_id)

    def permit_terms(self, location_id: UUID) -> None:
        self._require(self._policy.manage_terms(self._context.actor), location_id)

    def register(self, command: RegisterLocation) -> Location:
        host = self._policy.host_for(self._context.actor, command.host_organisation_id)
        self._require_timezone(command.details.timezone)
        location = Location.register(
            host, command.kind, command.code, command.details, self._context.now()
        )
        self._locations.add(location)
        self._record("location.registered", location)
        return location

    def change(self, command: ChangeLocation) -> Location:
        scope = self._policy.manage(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        if "timezone" in command.changes:
            self._require_timezone(command.changes["timezone"])
        location.change(command.changes, self._context.now())
        self._locations.save(scope, location, command.version)
        self._record("location.changed", location, changed=sorted(command.changes))
        return location

    def set_opening_hours(self, command: SetOpeningHours) -> Location:
        scope = self._policy.manage(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        now = self._context.now()
        location.reschedule(ever_opens=command.schedule.ever_opens, now=now)
        self._schedules.add(location.id, location.schedule_version, command.schedule, now)
        self._locations.save(scope, location, command.version)
        self._record("location.rescheduled", location, schedule_version=location.schedule_version)
        return location

    def set_terms(self, command: SetPointTerms) -> PointTerms:
        scope = self._policy.manage_terms(self._context.actor)
        location = self._load(scope, command.location_id)
        now = self._context.now()
        terms = self._terms.of(location.id)
        if terms is None:
            if command.version != 0:
                raise NotFound("This location has no terms yet.")
            terms = PointTerms.agree(location.id, command.agreed, now)
            self._terms.add(terms)
        else:
            terms.revise(command.version, command.agreed, self._today(location), now)
            self._terms.save(terms, command.version)
        subject = Subject("point_terms", location.id)
        self._audit.record(
            AuditRecord("point_terms.set", subject, terms.snapshot(), version=terms.version)
        )
        return terms

    def activate(self, command: LocationStep) -> Location:
        scope = self._policy.operate(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        now = self._context.now()
        location.activate(self._unmet(location, now), now)
        return self._moved(scope, location, "location.activated", command.version)

    def drain(self, command: LocationStep) -> Location:
        scope = self._policy.operate(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        location.drain(self._context.now())
        return self._moved(scope, location, "location.draining", command.version)

    def report_fault(self, command: LocationStep) -> Location:
        scope = self._policy.maintain(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        location.report_fault(self._context.now())
        return self._moved(scope, location, "location.fault_reported", command.version)

    def clear_fault(self, command: LocationStep) -> Location:
        scope = self._policy.maintain(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        location.clear_fault(self._context.now())
        return self._moved(scope, location, "location.fault_cleared", command.version)

    def lose_contact(self, location_id: UUID) -> Location:
        """For the health monitor. It and the two below act on the location as it is now."""
        scope = self._policy.operate(self._context.actor)
        location = self._load(scope, location_id)
        before = location.version
        location.lose_contact(self._context.now())
        return self._moved(scope, location, "location.contact_lost", before)

    def regain_contact(self, location_id: UUID) -> Location:
        scope = self._policy.operate(self._context.actor)
        location = self._load(scope, location_id)
        before = location.version
        location.regain_contact(self._context.now())
        return self._moved(scope, location, "location.contact_regained", before)

    def suspend(self, location_id: UUID) -> Location:
        """For the daily job that finds lapsed compliance records."""
        scope = self._policy.operate(self._context.actor)
        location = self._load(scope, location_id)
        before = location.version
        location.suspend(self._context.now())
        return self._moved(scope, location, "location.suspended", before)

    def _unmet(self, location: Location, now: datetime) -> frozenset[str]:
        unmet = set(self._requirements.unmet(location, now))
        if not self._schedules.of(location).ever_opens:
            unmet.add("opening hours")
        terms = self._terms.of(location.id)
        if location.needs_terms and (terms is None or not terms.in_force(self._today(location))):
            unmet.add("point terms")
        return frozenset(unmet)

    def _today(self, location: Location) -> date:
        return self._context.now().astimezone(zone_named(location.details.timezone)).date()

    def _require(self, scope: Scope, location_id: UUID) -> None:
        if self._locations.find(scope, location_id) is None:
            raise _missing()

    def _require_timezone(self, name: str) -> None:
        if not self._locations.knows_timezone(name):
            raise ValidationFailed("That time zone is not known.", code="unknown_timezone")

    def _load(self, scope: Scope, location_id: UUID, version: int | None = None) -> Location:
        location = self._locations.find_locked(scope, location_id)
        if location is None:
            raise _missing()
        if version is not None:
            location.require_version(version)
        return location

    def _moved(self, scope: Scope, location: Location, action: str, before: int) -> Location:
        self._locations.save(scope, location, before)
        self._record(action, location)
        return location

    def _record(self, action: str, location: Location, **facts: Any) -> None:
        snapshot = {**location.snapshot(), **facts}
        self._audit.record(
            AuditRecord(action, _subject(location), snapshot, version=location.version)
        )


@dataclass(frozen=True)
class LocationSpace:
    """What bounds the parcels at a location. max_parcels is None without terms in force."""

    location_id: UUID
    organisation_id: UUID
    accepts_new_parcels: bool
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
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._locations = locations
        self._terms = terms
        self._audit = audit

    def lock(self, location_id: UUID) -> LocationSpace | None:
        location = self._locations.find_locked(Scope.all_organisations(), location_id)
        if location is None:
            return None
        terms = self._terms.of(location_id)
        today = self._context.now().astimezone(zone_named(location.details.timezone)).date()
        in_force = terms is not None and terms.in_force(today)
        return LocationSpace(
            location_id=location.id,
            organisation_id=location.organisation_id,
            accepts_new_parcels=location.accepts_new_parcels,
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
                _subject(location),
                location.snapshot(),
                version=location.version,
            )
        )
        return True
