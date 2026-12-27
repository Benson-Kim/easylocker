from dataclasses import dataclass, field
from uuid import UUID

from app.features.locations.commands.readiness import Readiness
from app.features.locations.domain.activation import (
    ActivationRequest,
    require_what_is_never_waived,
)
from app.features.locations.domain.location import Location
from app.features.locations.policy import LocationPolicy
from app.features.locations.ports import ActivationRequests, InterimActivation, Locations, Standing
from app.shared.access import Permission
from app.shared.errors import AskerLeft, Conflict, Forbidden, NotFound
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import ActorKind, RequestContext


@dataclass(frozen=True)
class RequestActivation:
    location_id: UUID
    version: int
    reason: str = field(repr=False)


@dataclass(frozen=True)
class ActivationDecision:
    request_id: UUID
    version: int


class InterimActivationCommands:
    """Opens a location whose contract, compliance or device is not on record yet. One person
    asks and a different one approves. The location is always locked before its request."""

    def __init__(
        self,
        context: RequestContext,
        requests: ActivationRequests,
        locations: Locations,
        readiness: Readiness,
        interim: InterimActivation,
        standing: Standing,
        audit: AuditTrail,
        policy: LocationPolicy,
    ) -> None:
        self._context = context
        self._requests = requests
        self._locations = locations
        self._readiness = readiness
        self._interim = interim
        self._standing = standing
        self._audit = audit
        self._policy = policy

    def permit_ask(self, location_id: UUID) -> None:
        scope = self._policy.activate(self._context.actor)
        if self._locations.find(scope, location_id) is None:
            raise NotFound("Location not found.")

    def permit_decide(self, request_id: UUID) -> None:
        self._find(request_id)

    def ask(self, command: RequestActivation) -> ActivationRequest:
        self._require_allowed()
        now, person = self._context.now(), self._person()
        location = self._locked(command.location_id)
        location.require_version(command.version)
        missing = self._readiness.missing_records(location)
        request = ActivationRequest.ask(location, missing, command.reason, person, now)
        self._require_basics(location)
        self._replace_open_request(location)
        self._requests.add(request)
        self._record("location.activation_requested", request)
        return request

    def approve(self, command: ActivationDecision) -> ActivationRequest:
        self._require_allowed()
        now, person = self._context.now(), self._person()
        request, location = self._both(command)
        request.approve(location, person, now)
        if not self._standing.still_may(request.requested_by, Permission.LOCATIONS_ACTIVATE):
            raise AskerLeft
        self._requests.save(request, command.version)
        before = location.version
        missing = self._readiness.missing(location)
        require_what_is_never_waived(missing)
        still_missing = missing - set(request.waived)
        location.activate_without_records(still_missing, now)
        self._locations.save(self._policy.activate(self._context.actor), location, before)
        self._record("location.activation_approved", request)
        self._audit.record(
            AuditRecord(
                "location.activated",
                Subject("location", location.id),
                {
                    **location.snapshot(),
                    "waived": list(request.waived),
                    "request_id": str(request.id),
                },
                version=location.version,
            )
        )
        return request

    def decline(self, command: ActivationDecision) -> ActivationRequest:
        request, _ = self._both(command)
        request.decline(self._person(), self._context.now())
        self._requests.save(request, command.version)
        self._record("location.activation_declined", request)
        return request

    def _require_allowed(self) -> None:
        if not self._interim.is_allowed(self._context.now()):
            raise Conflict(
                "Locations now need their contract and compliance on record before they open.",
                code="interim_activation_off",
            )

    def _require_basics(self, location: Location) -> None:
        missing = self._readiness.missing_basics(location)
        if missing:
            raise Conflict(
                f"This location is not ready. Still missing: {', '.join(sorted(missing))}.",
                code="location_not_ready",
            )

    def _replace_open_request(self, location: Location) -> None:
        earlier = self._requests.open_for(location.id)
        if earlier is None:
            return
        if earlier.concerns(location):
            raise Conflict(
                "Someone already asked to open this location. Approve or decline that request.",
                code="activation_already_requested",
            )
        before = earlier.version
        earlier.lapse(self._context.now())
        self._requests.save(earlier, before)
        self._record("location.activation_lapsed", earlier)

    def _both(self, command: ActivationDecision) -> tuple[ActivationRequest, Location]:
        location = self._locked(self._find(command.request_id).location_id)
        request = self._find(command.request_id)
        request.require_version(command.version)
        return request, location

    def _find(self, request_id: UUID) -> ActivationRequest:
        scope = self._policy.activate(self._context.actor)
        request = self._requests.find(scope, request_id)
        if request is None:
            raise NotFound("Activation request not found.")
        return request

    def _locked(self, location_id: UUID) -> Location:
        scope = self._policy.activate(self._context.actor)
        location = self._locations.find_locked(scope, location_id)
        if location is None:
            raise NotFound("Location not found.")
        return location

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.kind is not ActorKind.PERSON or actor.id is None:
            raise Forbidden("Only a person can open a location this way.")
        return actor.id

    def _record(self, action: str, request: ActivationRequest) -> None:
        subject = Subject("location_activation_request", request.id)
        self._audit.record(
            AuditRecord(action, subject, request.snapshot(), version=request.version)
        )
