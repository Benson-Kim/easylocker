from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.custody.commands.alerts import Alerts
from app.features.custody.commands.applier import Applier, KnownDevices
from app.features.custody.commands.movements import Movements
from app.features.custody.commands.objecting import require_third_person
from app.features.custody.domain.chain import ChainLink
from app.features.custody.domain.exception import (
    CODE_WAS_RIGHT,
    SELLER_DID_NOT_ASK,
    CustodyException,
    ExceptionKind,
    Ruling,
)
from app.features.custody.domain.log import ClosedGap
from app.features.custody.domain.outcome import EventOutcome
from app.features.custody.domain.payloads import CustodyReport, read_payload
from app.features.custody.policy import CustodyPolicy
from app.features.custody.ports import (
    Answering,
    Chain,
    Corrections,
    EventLog,
    Exceptions,
    LockedParcel,
    MovementRefusedError,
    Outcomes,
    Parcels,
    RulesInForce,
    TwoPeople,
)
from app.features.devices.commands import DeviceLogs
from app.shared.errors import Conflict, Forbidden, NotFound, StaleVersion, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved
from easylocker_rules import Decision


@dataclass(frozen=True)
class CloseGap:
    """The numbers are what the person saw. If more has arrived since, they must look again."""

    device_id: UUID
    first_missing: int
    last_missing: int
    reason: str


@dataclass(frozen=True)
class ResolveException:
    exception_id: UUID
    version: int
    ruling: Ruling
    resolution: str
    approval_id: UUID | None = None


class RefusalDenials:
    """A recipient says that they never refused their parcel, to support or on its page. Whoever
    calls this has made sure that they speak for the recipient."""

    def __init__(
        self, parcels: Parcels, outcomes: Outcomes, alerts: Alerts, audit: AuditTrail
    ) -> None:
        self._parcels = parcels
        self._outcomes = outcomes
        self._alerts = alerts
        self._audit = audit

    def denied(self, parcel_id: UUID) -> UUID:
        """The task about it, the same one when it was denied before."""
        self._outcomes.lock_parcel(parcel_id)
        parcel = self._parcels.lock(parcel_id)
        if parcel is None:
            raise NotFound("Parcel not found.")
        task_id, is_news = self._alerts.refusal_denied(parcel_id)
        if not is_news:
            return task_id
        try:
            parcel.refusal_denied(task_id)
        except MovementRefusedError:
            raise Conflict("Nobody wrote down a refusal.", code="not_refused") from None
        self._audit.record(
            AuditRecord(
                "parcel.refusal_denied", Subject("parcel", parcel_id), {"task_id": str(task_id)}
            )
        )
        return task_id


class SupportCommands:
    """What people decide about the custody log. Each decision is recorded, with who made it."""

    def __init__(
        self,
        context: RequestContext,
        devices: DeviceLogs,
        known_devices: KnownDevices,
        parcels: Parcels,
        log: EventLog,
        outcomes: Outcomes,
        chain: Chain,
        exceptions: Exceptions,
        movements: Movements,
        applier: Applier,
        rules: RulesInForce,
        two_people: TwoPeople,
        audit: AuditTrail,
        policy: CustodyPolicy,
        uninvolved: Uninvolved,
        answering: Answering,
        corrections: Corrections,
        denials: RefusalDenials,
    ) -> None:
        self._denials = denials
        self._context = context
        self._devices = devices
        self._known_devices = known_devices
        self._parcels = parcels
        self._log = log
        self._outcomes = outcomes
        self._chain = chain
        self._exceptions = exceptions
        self._movements = movements
        self._applier = applier
        self._rules = rules
        self._two_people = two_people
        self._audit = audit
        self._policy = policy
        self._uninvolved = uninvolved
        self._answering = answering
        self._corrections = corrections

    def permit_closing_gaps(self) -> None:
        self._policy.review_device_events(self._context.actor)

    def permit_resolving(self) -> None:
        self._policy.resolve_exceptions(self._context.actor)

    def close_gap(self, command: CloseGap) -> None:
        """Gives up on the first missing numbers. The events behind them are judged next, by the
        job or by the device's next batch."""
        self.permit_closing_gaps()
        now, person = self._context.now(), self._person()
        device = self._devices.lock(command.device_id)
        if person in (device.owner.user_id, device.registered_by):
            raise Forbidden("Someone else has to decide about this device.", code="own_device")
        held = device.log
        behind = self._log.first_behind(device.id, held.acknowledged_through)
        if behind is None:
            raise Conflict("No event is missing.", code="no_gap")
        actual = (held.acknowledged_through + 1, behind.sequence - 1)
        if actual != (command.first_missing, command.last_missing):
            raise Conflict("More events have arrived. Look again.", code="gap_changed")
        if held.judged_through < held.acknowledged_through:
            raise Conflict("Earlier events are still being checked.", code="not_judged_yet")
        if now - behind.received_at < self._rules.at(now).gap_alert:
            raise Conflict("The missing events may still come.", code="gap_too_young")
        self._log.add_gap(ClosedGap(device.id, *actual, command.reason, person, now))
        known = self._log.held(device.id, command.last_missing, ())
        device.hold(known.contiguous_through(), held.last_sequence)
        device.judged(command.last_missing, held.effective_at)
        self._devices.save(device)
        self._audit.record(
            AuditRecord(
                "device.gap_closed",
                Subject("device", device.id),
                {"first_missing": actual[0], "last_missing": actual[1]},
            )
        )
        alert = self._exceptions.lock_gap(device.id, command.first_missing)
        if alert is not None and alert.resolved_at is None:
            before = alert.version
            alert.gap_closed(command.reason, person, now)
            self._saved("custody_exception.resolved", alert, before)

    def refusal_denied(self, parcel_id: UUID) -> UUID:
        """The recipient told support that they never refused it."""
        self.permit_resolving()
        return self._denials.denied(parcel_id)

    def review(self, exception_id: UUID, version: int) -> None:
        found = self._locked(exception_id, version)
        found.review(self._person(), self._context.now())
        self._saved("custody_exception.review_started", found, version)

    def escalate(self, exception_id: UUID, version: int) -> None:
        found = self._locked(exception_id, version)
        found.escalate(self._context.now())
        self._saved("custody_exception.escalated", found, version)

    def resolve(self, command: ResolveException) -> None:
        """Accepting applies the refused event now. Rejecting leaves the chain as it is. Either
        way a corrective entry names the event it settles, and nothing is edited. Goods that were
        put back go on to their recipient or back to their seller, and so does a parcel whose
        refusal was in doubt."""
        found = self._locked(command.exception_id, command.version)
        person, now = self._person(), self._context.now()
        self._require_uninvolved(found, person)
        found.resolve(command.ruling, command.resolution, person, now)
        if found.parcel_id is not None:
            self._outcomes.lock_parcel(found.parcel_id)
        parcel = self._parcels.lock(found.parcel_id) if found.parcel_id else None
        moved = False
        if command.ruling is Ruling.ACCEPTED:
            self._accept(found, parcel, person, command.approval_id)
            moved = True
        elif command.ruling in (Ruling.RESUMED, Ruling.SENT_BACK) and parcel is not None:
            _go_on_or_back(found, parcel, command.ruling)
        elif command.ruling is Ruling.REJECTED and parcel is not None and found.parcel_id:
            stays = parcel.holder
            self._chain.add(
                ChainLink.corrective(
                    found.parcel_id, stays, stays, found.device_event_ids, person, now
                )
            )
        for event_id in () if found.is_objection else found.device_event_ids:
            outcome = self._outcomes.of(event_id)
            if outcome.state.value in ("conflict", "quarantined"):
                self._outcomes.save(outcome.settled())
        self._saved("custody_exception.resolved", found, command.version)
        if moved and found.parcel_id is not None:
            self._applier.recheck(found.parcel_id)

    def _accept(
        self,
        found: CustodyException,
        parcel: LockedParcel | None,
        person: UUID,
        approval_id: UUID | None,
    ) -> None:
        if parcel is None or found.device_id is None or len(found.device_event_ids) != 1:
            raise Conflict("The parcel is not known yet.", code="unknown_parcel")
        outcome = self._outcomes.of(found.device_event_ids[0])
        stored = self._outcomes.event(outcome.event_id)
        event = stored.entry.event
        report = read_payload(event.kind, event.payload, event.occurred_at_ms) if event else None
        if not isinstance(report, CustodyReport):
            raise Conflict("This event moves no parcel.", code="not_a_movement")
        said = report.event
        if said.from_holder != parcel.holder:
            raise Conflict(
                "The parcel is with someone else now, so this event cannot be applied.",
                code="holder_moved_on",
            )
        movement = said.movement(parcel.leg_kind(said.leg_id))
        if movement in ("HANDOVER", "RETURN_HANDOVER") and found.kind not in CODE_WAS_RIGHT:
            self._require_two_people(found, approval_id)
        decision = Decision(
            "APPLY", movement=movement, reported_by=outcome.reported_by or "RECEIVING"
        )
        now = self._context.now()
        occurred_at = _when(outcome, stored.received_at)
        device = self._known_devices(found.device_id)
        refusal = self._movements.accept(
            parcel, device, stored, report, decision, occurred_at, person, now
        )
        if refusal is not None:
            raise Conflict(
                f"The parcel's own rules refuse this movement ({refusal.why}).",
                code="movement_refused",
            )

    def _require_two_people(self, found: CustodyException, approval_id: UUID | None) -> None:
        """Without a code that was checked, one person could turn a refusal into a delivery."""
        if approval_id is None:
            raise Conflict(
                "No valid code was shown, so a second person has to agree. Ask for an approval.",
                code="approval_needed",
            )
        for person in self._two_people.accepting(found.id, approval_id):
            self._require_uninvolved(found, person)

    def _require_uninvolved(self, found: CustodyException, person: UUID) -> None:
        if found.parcel_id is not None:
            self._uninvolved.require(Subject("parcel", found.parcel_id), person)
        if found.is_objection:
            require_third_person(person, self._had_a_part(found))
        if found.device_id is None:
            return
        device = self._known_devices(found.device_id)
        if person in (device.owner.user_id, device.registered_by):
            raise Forbidden("Someone else has to decide about this.", code="own_device")

    def _had_a_part(self, found: CustodyException) -> list[UUID | None]:
        if found.detail == SELLER_DID_NOT_ASK:
            return [found.person_id]
        [correction_id] = found.device_event_ids
        correction = self._corrections.lock(correction_id)
        wrote = [correction.written_by, correction.applied_by] if correction else []
        return [*wrote, *self._answering.agreed_to(correction_id)]

    def _locked(self, exception_id: UUID, version: int) -> CustodyException:
        self.permit_resolving()
        found = self._exceptions.lock(exception_id)
        if found is None:
            raise NotFound("Exception not found.")
        if found.version != version:
            raise StaleVersion
        return found

    def _saved(self, action: str, exception: CustodyException, before: int) -> None:
        self._exceptions.save(exception, before)
        self._audit.record(
            AuditRecord(
                action,
                Subject("custody_exception", exception.id),
                exception.snapshot(),
                version=exception.version,
            )
        )

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        return actor.id


def _when(outcome: EventOutcome, received_at: datetime) -> datetime:
    """A time refused as impossible is replaced by the moment the server heard of it."""
    usable = outcome.effective_at if outcome.reason != "BAD_TIME" else None
    return usable or received_at


def _go_on_or_back(found: CustodyException, parcel: LockedParcel, ruling: Ruling) -> None:
    try:
        if found.kind is ExceptionKind.REFUSAL_IN_DOUBT:
            answer = parcel.refusal_withdrawn if ruling is Ruling.RESUMED else parcel.refusal_stands
            answer(found.id)
        elif ruling is Ruling.RESUMED:
            parcel.go_on(found.id)
        else:
            parcel.go_back(found.id)
    except MovementRefusedError as refused:
        raise Conflict(
            f"The parcel's own rules refuse this ({refused.refusal}).", code="movement_refused"
        ) from None
