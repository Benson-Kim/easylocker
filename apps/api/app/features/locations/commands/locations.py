from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from app.features.locations.commands.readiness import Readiness, local_date
from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import Schedule
from app.features.locations.domain.terms import AgreedTerms, PointTerms, TermsNotice
from app.features.locations.domain.values import LocationDetails, LocationKind, LocationStatus
from app.features.locations.events import BACK_IN_SERVICE, OUT_OF_SERVICE, TERMS_WILL_CHANGE
from app.features.locations.policy import LocationPolicy
from app.features.locations.ports import (
    Locations,
    NoticeInForce,
    Outages,
    Schedules,
    Standing,
    TermsOfLocations,
)
from app.shared.access import Permission
from app.shared.errors import AskerLeft, NotFound, Unauthenticated, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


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
        readiness: Readiness,
        outages: Outages,
        notice: NoticeInForce,
        standing: Standing,
        audit: AuditTrail,
        outbox: Outbox,
        policy: LocationPolicy,
    ) -> None:
        self._context = context
        self._locations = locations
        self._schedules = schedules
        self._terms = terms
        self._readiness = readiness
        self._outages = outages
        self._notice = notice
        self._standing = standing
        self._audit = audit
        self._outbox = outbox
        self._policy = policy

    def permit_register(self) -> None:
        self._policy.manage(self._context.actor)

    def permit_manage(self, location_id: UUID) -> None:
        self._require(self._policy.manage(self._context.actor), location_id)

    def permit_operate(self, location_id: UUID) -> None:
        self._require(self._policy.operate(self._context.actor), location_id)

    def permit_activate(self, location_id: UUID) -> None:
        self._require(self._policy.activate(self._context.actor), location_id)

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
        elif location.is_in_service:
            terms.propose(
                command.version, command.agreed, self._person(), self._notice_for(location), now
            )
            self._terms.save(terms, command.version)
        else:
            terms.revise(command.version, command.agreed, local_date(self._context, location), now)
            self._terms.save(terms, command.version)
        self._record_terms("point_terms.set", terms)
        return terms

    def approve_terms(self, command: LocationStep) -> PointTerms:
        location, terms = self._terms_of(command)
        notice, now = self._notice_for(location), self._context.now()
        terms.approve(command.version, self._person(), notice, now)
        if terms.next is None or not self._standing.still_may(
            terms.next.proposed_by, Permission.POINT_TERMS_MANAGE
        ):
            raise AskerLeft
        self._terms.save(terms, command.version)
        self._record_terms("point_terms.approved", terms)
        payload = {"organisation_id": str(location.organisation_id)}
        self._outbox.enqueue(TERMS_WILL_CHANGE, payload, subject=_subject(location))
        return terms

    def withdraw_terms(self, command: LocationStep) -> PointTerms:
        _, terms = self._terms_of(command)
        terms.withdraw(command.version, self._context.now())
        self._terms.save(terms, command.version)
        self._record_terms("point_terms.withdrawn", terms)
        return terms

    def start_next_terms(self, location_id: UUID) -> bool:
        """For the job. On the day itself, by the clock of the location."""
        location = self._load(self._policy.manage_terms(self._context.actor), location_id)
        terms = self._terms.of(location.id)
        if terms is None:
            return False
        before, today = terms.version, local_date(self._context, location)
        if not terms.start_next(today, self._context.now()):
            return False
        self._terms.save(terms, before)
        self._record_terms("point_terms.started", terms)
        return True

    def _terms_of(self, command: LocationStep) -> tuple[Location, PointTerms]:
        scope = self._policy.manage_terms(self._context.actor)
        location = self._load(scope, command.location_id)
        terms = self._terms.of(location.id)
        if terms is None:
            raise NotFound("This location has no terms yet.")
        return location, terms

    def _notice_for(self, location: Location) -> TermsNotice:
        days = self._notice.days(self._context.now())
        return TermsNotice(local_date(self._context, location), days)

    def _record_terms(self, action: str, terms: PointTerms) -> None:
        subject = Subject("point_terms", terms.location_id)
        self._audit.record(AuditRecord(action, subject, terms.snapshot(), version=terms.version))

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        return actor.id

    def activate(self, command: LocationStep) -> Location:
        scope = self._policy.activate(self._context.actor)
        location = self._load(scope, command.location_id, command.version)
        location.activate(self._readiness.missing(location), self._context.now())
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
        self._follow_outage(location)
        return location

    def _follow_outage(self, location: Location) -> None:
        now, told = self._context.now(), location.people_are_told
        if location.time_stands_still:
            faulty, topic = location.status is LocationStatus.FAULT, OUT_OF_SERVICE
            outage_id = self._outages.keep_open(location.id, now, told=told, faulty=faulty)
        else:
            outage_id, topic = self._outages.close(location.id, now), BACK_IN_SERVICE
        if outage_id is not None:
            self._outbox.enqueue(topic, {"outage_id": str(outage_id)}, subject=_subject(location))

    def _record(self, action: str, location: Location, **facts: Any) -> None:
        snapshot = {**location.snapshot(), **facts}
        self._audit.record(
            AuditRecord(action, _subject(location), snapshot, version=location.version)
        )
