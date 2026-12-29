from datetime import datetime
from uuid import UUID

from app.features.custody.domain.exception import CustodyException, ExceptionKind
from app.features.custody.ports import (
    EventLog,
    Exceptions,
    Grants,
    Outcomes,
    RulesInForce,
    Watched,
    WatchedPeople,
)
from app.features.devices.commands import DeviceLogs
from app.shared.request_context import RequestContext

ABOUT_NUMBERS = (ExceptionKind.NUMBER_CHANGE_ASKED, ExceptionKind.NUMBER_CHANGE_OBJECTED)


class Alerts:
    """Tells support about what will not settle by itself."""

    def __init__(
        self,
        context: RequestContext,
        devices: DeviceLogs,
        log: EventLog,
        outcomes: Outcomes,
        exceptions: Exceptions,
        grants: Grants,
        watched: Watched,
        people: WatchedPeople,
        rules: RulesInForce,
    ) -> None:
        self._context = context
        self._devices = devices
        self._log = log
        self._outcomes = outcomes
        self._exceptions = exceptions
        self._grants = grants
        self._watched = watched
        self._people = people
        self._rules = rules

    def gap(self, device_id: UUID) -> bool:
        """Raised once for each gap, when an event has waited too long behind it."""
        now = self._context.now()
        held = self._devices.lock(device_id).log
        behind = self._log.first_behind(device_id, held.acknowledged_through)
        if behind is None or behind.sequence == held.acknowledged_through + 1:
            return False
        if now - behind.received_at < self._rules.at(now).gap_alert:
            return False
        return self._exceptions.add(
            CustodyException.open(
                ExceptionKind.SEQUENCE_GAP,
                now,
                device_id=device_id,
                first_missing=held.acknowledged_through + 1,
                last_missing=behind.sequence - 1,
            )
        )

    def unconfirmed(self, event_id: UUID) -> bool:
        """The releasing side stays liable. Someone asks the other side what it received."""
        outcome = self._outcomes.of(event_id)
        if not outcome.awaiting_confirmation or outcome.parcel_id is None:
            return False
        return self._exceptions.add(
            CustodyException.open(
                ExceptionKind.UNCONFIRMED,
                self._context.now(),
                parcel_id=outcome.parcel_id,
                device_id=self._outcomes.event(event_id).device_id,
                device_event_ids=(event_id,),
            )
        )

    def code_locked(self, parcel_id: UUID) -> bool:
        """The recipient cannot get the parcel until somebody has spoken to them."""
        now = self._context.now()
        if not self._watched.has_no_code(parcel_id):
            return False
        return self._exceptions.add(
            CustodyException.open(
                ExceptionKind.CODE_LOCKED,
                now,
                parcel_id=parcel_id,
                due_at=now + self._rules.at(now).answer_locked_within,
            )
        )

    def message_not_delivered(self, parcel_id: UUID, message: str, due_at: datetime) -> bool:
        """Somebody was to hear of their parcel and did not. A person calls them."""
        if not self._watched.reached_nobody(parcel_id):
            return False
        return self._exceptions.add(
            CustodyException.open(
                ExceptionKind.MESSAGE_NOT_DELIVERED,
                self._context.now(),
                parcel_id=parcel_id,
                detail=message,
                due_at=due_at,
            )
        )

    def number_change(self, parcel_id: UUID, *, is_objected: bool) -> bool:
        """The recipient has no code meanwhile, or waits for the right person to get it."""
        now = self._context.now()
        if not self._watched.number_change_waits(parcel_id, is_objected=is_objected):
            return False
        asked, objected = ExceptionKind.NUMBER_CHANGE_ASKED, ExceptionKind.NUMBER_CHANGE_OBJECTED
        return self._exceptions.add(
            CustodyException.open(
                objected if is_objected else asked,
                now,
                parcel_id=parcel_id,
                due_at=now + self._rules.at(now).answer_locked_within,
            )
        )

    def given_to_earlier_number(self, parcel_id: UUID) -> bool:
        """Somebody finds out whether the right person has it."""
        now = self._context.now()
        return self._exceptions.add(
            CustodyException.open(
                ExceptionKind.GIVEN_TO_EARLIER_NUMBER,
                now,
                parcel_id=parcel_id,
                due_at=now + self._rules.at(now).decide_within,
            )
        )

    def standing_still(self, parcel_id: UUID, status: str) -> bool:
        """Raised again after the same time, when somebody looked and it still stands there."""
        now, kind = self._context.now(), ExceptionKind.STANDING_STILL
        if self._exceptions.raised_since(parcel_id, kind, now - self._watched.longest_in(status)):
            return False
        return self._exceptions.add(
            CustodyException.open(
                kind,
                now,
                parcel_id=parcel_id,
                detail=status,
                due_at=now + self._rules.at(now).decide_within,
            )
        )

    def phone_on_hold(
        self,
        device_id: UUID,
        person_id: UUID,
        organisation_id: UUID,
        reason: str,
        *,
        codes_stop: bool,
        has_left: bool,
    ) -> None:
        """Whoever loses their phone may lose their income, so a person hears them within a day.
        Somebody who left is not heard. What they still have by the record is fetched."""
        now = self._context.now()
        if codes_stop:
            self._grants.revoke_all_on(device_id)
        if has_left and not self._people.has_parcels(person_id, organisation_id):
            return
        kind = ExceptionKind.LEFT_WITH_PARCELS if has_left else ExceptionKind.PHONE_ON_HOLD
        self._exceptions.add(
            CustodyException.open(
                kind,
                now,
                device_id=device_id,
                person_id=person_id,
                detail=reason,
                due_at=now + self._rules.at(now).hear_within,
            )
        )

    def phone_back(self, device_id: UUID) -> None:
        found = self._exceptions.open_about_device(device_id, ExceptionKind.PHONE_ON_HOLD)
        if found is not None:
            self._settle(found)

    def rider_silent(self, person_id: UUID) -> bool:
        """Raised again only when the rider was heard of or handed something on in between."""
        now, kind = self._context.now(), ExceptionKind.RIDER_SILENT
        if not self._people.is_silent(person_id):
            return False
        if self._exceptions.raised_about(person_id, kind, self._people.heard_of(person_id)):
            return False
        return self._exceptions.add(
            CustodyException.open(
                kind,
                now,
                person_id=person_id,
                due_at=now + self._rules.at(now).call_rider_within,
            )
        )

    def look_at_person(self, exception_id: UUID) -> bool:
        """Ends a task about a person when there is nothing left to do, and escalates the call of
        a silent rider that nobody took up in time."""
        found = self._exceptions.lock(exception_id)
        if found is None or found.resolved_at is not None or found.person_id is None:
            return False
        if found.kind is ExceptionKind.RIDER_SILENT and self._people.is_silent(found.person_id):
            if not found.is_neglected(self._context.now()):
                return False
            before = found.version
            found.escalate(self._context.now())
            self._exceptions.save(found, before)
            return True
        if found.kind is ExceptionKind.LEFT_WITH_PARCELS and self._people.has_parcels(
            found.person_id
        ):
            return False
        self._settle(found)
        return True

    def _settle(self, found: CustodyException) -> None:
        before = found.version
        found.settle_itself(self._context.now())
        self._exceptions.save(found, before)

    def settle_if_over(self, exception_id: UUID) -> bool:
        """A task about a parcel ends by itself when the parcel moved or the code was replaced."""
        found = self._exceptions.lock(exception_id)
        if found is None or found.resolved_at is not None or found.parcel_id is None:
            return False
        if found.kind is ExceptionKind.CODE_LOCKED:
            is_over = not self._watched.has_no_code(found.parcel_id)
        elif found.kind is ExceptionKind.MESSAGE_NOT_DELIVERED:
            is_over = not self._watched.reached_nobody(found.parcel_id)
        elif found.kind in ABOUT_NUMBERS:
            is_over = not self._watched.number_change_waits(
                found.parcel_id, is_objected=found.kind is ExceptionKind.NUMBER_CHANGE_OBJECTED
            )
        else:
            is_over = self._watched.moved_since(found.parcel_id, found.created_at)
        if is_over:
            self._settle(found)
        return is_over

    def device_revoked(self, device_id: UUID) -> None:
        """Whoever has the device now finds that no code it was sent opens anything."""
        self._grants.revoke_all_on(device_id)

    def key_lost(self, device_id: UUID, *, lost: bool, first: int | None, last: int | None) -> None:
        """A retired phone's codes stop working, and what it never sent is written down. Losing a
        key is not treated as fraud."""
        self._grants.revoke_all_on(device_id)
        if not lost:
            return
        self._exceptions.add(
            CustodyException.open(
                ExceptionKind.MISSING_EVENTS,
                self._context.now(),
                device_id=device_id,
                first_missing=first,
                last_missing=last,
            )
        )
