from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from uuid import UUID

from app.features.visits.domain import Place, Stop, Tries, Visit, Whose, metres_between
from app.features.visits.policy import VisitPolicy
from app.features.visits.ports import Parcels, TermsInForce, Visits
from app.shared.errors import NotFound
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from easylocker_rules import judge_visit

__all__ = [
    "DecideVisit",
    "Deciding",
    "MadeVisit",
    "Place",
    "Recording",
    "Stop",
    "Tries",
    "Whose",
]


@dataclass(frozen=True)
class MadeVisit:
    device_event_id: UUID
    whose: Whose
    stop: Stop
    tries: Tries
    said_paid: bool
    seen_at: Place | None = field(default=None, repr=False)
    meant_for: Place | None = field(default=None, repr=False)
    after_hand_on: bool = False


class Recording:
    """Keeps what a rider's phone told of a stop. The parcel is locked by the caller, so two
    records of one evening never both count."""

    def __init__(self, context: RequestContext, visits: Visits, terms: TermsInForce) -> None:
        self._context = context
        self._visits = visits
        self._terms = terms

    def is_with_another(self, parcel_id: UUID, at: datetime, between: timedelta) -> bool:
        return self._visits.counted_near(parcel_id, at, between)

    def record(self, made: MadeVisit) -> Visit:
        now = self._context.now()
        stop = _measured(made)
        judged = judge_visit(
            stop.reason,  # type: ignore[arg-type]
            stop.facts,
            made.said_paid,
            self._terms.at(now),
        )
        visit = Visit.judged(made.device_event_id, made.whose, stop, made.tries, judged, now)
        if made.after_hand_on:
            visit.was_after_hand_on()
        if self._visits.is_paid_near(visit, self._terms.between(now)):
            visit.is_paid_with_another()
        self._visits.add(visit)
        return visit


def _measured(made: MadeVisit) -> Stop:
    """The distance is measured here when both places are known. What the phone worked out itself
    is only the next best."""
    stop = made.stop
    if stop.facts is None or made.seen_at is None or made.meant_for is None:
        return stop
    metres = metres_between(made.seen_at, made.meant_for)
    return replace(stop, facts=replace(stop.facts, distance_m=metres))


@dataclass(frozen=True)
class DecideVisit:
    visit_id: UUID
    version: int
    is_due: bool
    was_there: bool
    reason: str = field(repr=False)


class Deciding:
    """A person looked at what the phone could not show: asked the buyer, or the rider."""

    def __init__(
        self,
        context: RequestContext,
        visits: Visits,
        terms: TermsInForce,
        parcels: Parcels,
        audit: AuditTrail,
        policy: VisitPolicy,
    ) -> None:
        self._context = context
        self._visits = visits
        self._terms = terms
        self._parcels = parcels
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.decide(self._context.actor)

    def decide(self, command: DecideVisit) -> Visit:
        """The parcel is locked first, as when a visit is recorded, so that a second visit of the
        same evening cannot be paid in between."""
        by, now = self._policy.decide(self._context.actor), self._context.now()
        parcel_id = self._visits.parcel_of(command.visit_id)
        if parcel_id is None:
            raise NotFound("Visit not found.")
        self._parcels.hold(parcel_id)
        visit = self._visits.get(command.visit_id)
        if visit is None:
            raise NotFound("Visit not found.")
        gives_back = visit.decide(
            command.version,
            is_due=command.is_due,
            was_there=command.was_there,
            reason=command.reason,
            by=by,
            is_paid_with_another=self._visits.is_paid_near(visit, self._terms.between(now)),
            now=now,
        )
        self._visits.save(visit, command.version)
        if gives_back:
            self._parcels.give_a_try_back(parcel_id, visit.id)
        subject = Subject("visit", visit.id)
        self._audit.record(
            AuditRecord("visit.decided", subject, visit.snapshot(), version=visit.version)
        )
        return visit
