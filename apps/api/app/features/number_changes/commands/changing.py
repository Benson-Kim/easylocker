from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID

from app.features.number_changes.commands import refusals
from app.features.number_changes.domain.change import Because, NumberChange, Side
from app.features.number_changes.events import (
    CHANGE_OBJECTED,
    CHANGE_STARTED,
    CHANGE_WRITTEN,
    GIVEN_TO_EARLIER_NUMBER,
)
from app.features.number_changes.policy import NumberChangePolicy
from app.features.number_changes.ports import (
    ChangingParcel,
    Codes,
    EarlierPhone,
    NumberChanges,
    Parcels,
    People,
    TwoPeople,
    Waits,
)
from app.shared.errors import Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject, Topic
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from app.shared.typed_words import refuse_numbers_in

LONGEST_FOR_THE_MESSAGE = timedelta(hours=24)
"""A phone that is off hears of it later, and the change waits that long for it."""
CLOCKS_DIFFER_BY = timedelta(minutes=5)
"""A seller who corrects the number while the rider stands there has done nothing wrong, and the
clock of the rider's phone is not ours. Before it left the seller could change it anyway."""


@dataclass(frozen=True)
class WriteChange:
    parcel_id: UUID
    to_phone: str = field(repr=False)
    because: Because
    evidence: str = field(repr=False)


@dataclass(frozen=True)
class StartChange:
    change_id: UUID
    version: int
    approval_id: UUID


@dataclass(frozen=True)
class DecideChange:
    change_id: UUID
    version: int
    stands: bool
    note: str = field(repr=False)


@dataclass(frozen=True)
class Tools:
    changes: NumberChanges
    parcels: Parcels
    people: People
    two_people: TwoPeople
    codes: Codes
    earlier: EarlierPhone
    waits: Waits
    outbox: Outbox
    audit: AuditTrail
    policy: NumberChangePolicy


class ChangingNumbers:
    """Holds the parcel first and the change after it, like everything that moves a parcel."""

    def __init__(self, context: RequestContext, tools: Tools) -> None:
        self._context = context
        self._tools = tools

    def permit_asking(self) -> None:
        self._tools.policy.ask(self._context.actor)

    def permit_deciding(self) -> None:
        self._tools.policy.decide(self._context.actor)

    def permit_the_seller(self) -> None:
        self._tools.policy.answer_for_seller(self._context.actor)

    def write(self, command: WriteChange) -> UUID:
        """Changes nothing yet. What the second person agrees to is this record."""
        actor, now = self._context.actor, self._context.now()
        scope, is_staff = self._tools.policy.ask(actor), self._tools.policy.is_staff(actor)
        refuse_numbers_in(command.evidence)
        parcel = self._held(scope, command.parcel_id)
        if parcel.is_with_the_seller:
            raise refusals.still_with_the_seller()
        self._require_possible(parcel, command.to_phone)
        person = self._person()
        if is_staff:
            self._require_nobody_of(parcel, command.to_phone, [person])
        change = NumberChange.write(
            parcel.id,
            parcel.seller_id,
            parcel.phone,
            command.to_phone,
            command.because,
            command.evidence,
            person,
            now,
            by_seller=not is_staff,
        )
        self._tools.changes.add(change)
        self._record("recipient_phone.change_written", change)
        self._announce(CHANGE_WRITTEN, change, by_seller=change.by_seller)
        return change.id

    def corrected_alone(
        self, parcel_id: UUID, seller_id: UUID, from_phone: str, to_phone: str
    ) -> None:
        """The parcel is held, and its seller has just corrected the number."""
        who, now = self._person(), self._context.now()
        change = NumberChange.corrected_alone(parcel_id, seller_id, from_phone, to_phone, who, now)
        self._tools.changes.add(change)
        self._record("recipient_phone.corrected_alone", change)

    def had_left(self, parcel_id: UUID, left_at: datetime) -> str | None:
        """The parcel is held, and a record that comes late says when it left its seller. Returns
        the number it had then, when the seller changed it alone afterwards."""
        too_late = self._tools.changes.corrected_alone_since(parcel_id, left_at + CLOCKS_DIFFER_BY)
        if not too_late:
            return None
        first, last = too_late[0], too_late[-1]
        if first.from_phone == last.to_phone:
            return None
        before = last.version
        last.was_late(first.from_phone, self._context.now())
        self._save(last, before, "recipient_phone.correction_was_late")
        self._announce(CHANGE_WRITTEN, last, by_seller=True)
        return last.from_phone

    def seller_answers(self, change_id: UUID, version: int, *, agrees: bool) -> None:
        scope = self._tools.policy.answer_for_seller(self._context.actor)
        change, _ = self._opened(scope, change_id, version)
        if agrees:
            change.seller_agrees(self._person(), self._context.now())
            self._save(change, version, "recipient_phone.seller_agreed")
        else:
            self._stop(change, Side.SELLER, None)

    def start(self, command: StartChange) -> None:
        """No code opens the parcel from here on, until the change takes effect or is taken back."""
        self.permit_deciding()
        change, parcel = self._opened(Scope.all_organisations(), command.change_id, command.version)
        change.require_ready_to_start()
        self._require_possible(parcel, change.to_phone)
        people = self._tools.two_people.agreed(change.id, command.approval_id)
        self._require_nobody_of(parcel, change.to_phone, [*people, self._person()])
        now = self._context.now()
        change.start(people, self._tools.waits.until(now), now)
        self._save(change, command.version, "recipient_phone.change_started")
        self._tools.codes.follow(parcel.id)
        self._announce(CHANGE_STARTED, change)

    def stop(self, change_id: UUID, version: int, note: str) -> None:
        """For whoever calls and says that it is not right. One person of the staff is enough."""
        self.permit_deciding()
        refuse_numbers_in(note)
        change, _ = self._opened(Scope.all_organisations(), change_id, version)
        self._stop(change, Side.STAFF, note)

    def recipient_objects(self, parcel_id: UUID) -> bool:
        """The caller has let them in. Saying it twice is harmless."""
        parcel = self._tools.parcels.hold(Scope.all_organisations(), parcel_id)
        change = self._tools.changes.lock_open(parcel_id) if parcel else None
        if change is None or change.started_at is None:
            return False
        if change.objected_at is None:
            self._stop(change, Side.RECIPIENT, None)
        return True

    def decide(self, command: DecideChange) -> None:
        self.permit_deciding()
        refuse_numbers_in(command.note)
        change, parcel = self._opened(Scope.all_organisations(), command.change_id, command.version)
        person, now = self._person(), self._context.now()
        self._require_nobody_of(parcel, change.to_phone, [person])
        change.decide(person, command.note, now, stands=command.stands)
        self._save(change, command.version, "recipient_phone.change_decided")
        if not change.is_open:
            self._tools.codes.follow(change.parcel_id)

    def go_on(self, change_id: UUID) -> bool:
        """For the job. Takes effect when the time is over, and ends with its parcel."""
        found = self._tools.changes.find(change_id)
        if found is None:
            return False
        parcel = self._tools.parcels.hold(Scope.all_organisations(), found.parcel_id)
        change = self._tools.changes.lock(change_id)
        if parcel is None or change is None or not change.is_open:
            return False
        before, now = change.version, self._context.now()
        if parcel.is_over:
            had_no_code = change.stops_codes
            change.overtake(now)
            self._save(change, before, "recipient_phone.change_overtaken")
            if had_no_code and parcel.was_delivered:
                self._announce(GIVEN_TO_EARLIER_NUMBER, change)
            return True
        if not change.is_due(now) or self._still_unheard(change):
            return False
        change.take_effect(now)
        self._save(change, before, "recipient_phone.changed")
        self._tools.parcels.change_phone(parcel.id, change.to_phone)
        self._tools.codes.follow(parcel.id)
        return True

    def _still_unheard(self, change: NumberChange) -> bool:
        """A third person who looked at it has heard the other side."""
        if change.decided_at is not None or change.started_at is None:
            return False
        if self._context.now() >= change.started_at + LONGEST_FOR_THE_MESSAGE:
            return False
        return self._tools.earlier.heard(change.id) == "on_its_way"

    def _stop(self, change: NumberChange, side: Side, note: str | None) -> None:
        before, had_no_code = change.version, change.stops_codes
        change.object(side, note, self._context.now())
        self._save(change, before, "recipient_phone.change_objected")
        if had_no_code and not change.is_open:
            self._tools.codes.follow(change.parcel_id)
        if change.is_open:
            self._announce(CHANGE_OBJECTED, change)

    def _opened(
        self, scope: Scope, change_id: UUID, version: int
    ) -> tuple[NumberChange, ChangingParcel]:
        found = self._tools.changes.find(change_id)
        parcel = self._tools.parcels.hold(scope, found.parcel_id) if found else None
        change = self._tools.changes.lock(change_id) if parcel else None
        if change is None or parcel is None:
            raise refusals.change_not_found()
        change.require_version(version)
        return change, parcel

    def _held(self, scope: Scope, parcel_id: UUID) -> ChangingParcel:
        parcel = self._tools.parcels.hold(scope, parcel_id)
        if parcel is None:
            raise refusals.parcel_not_found()
        return parcel

    def _require_possible(self, parcel: ChangingParcel, to_phone: str) -> None:
        if not parcel.may_change:
            raise refusals.too_late()
        if self._tools.people.has_part_in(to_phone, parcel.seller_id):
            raise refusals.somebody_has_a_part()

    def _require_nobody_of(
        self, parcel: ChangingParcel, to_phone: str, people: Collection[UUID]
    ) -> None:
        """Nobody decides about a parcel that is, or would be, their own."""
        if {parcel.phone, to_phone} & set(self._tools.people.phones_of(people)):
            raise refusals.own_parcel()

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        return actor.id

    def _save(self, change: NumberChange, before: int, action: str) -> None:
        self._tools.changes.save(change, before)
        self._record(action, change)

    def _record(self, action: str, change: NumberChange) -> None:
        subject = Subject("recipient_phone_change", change.id)
        self._tools.audit.record(
            AuditRecord(action, subject, change.snapshot(), version=change.version)
        )

    def _announce(self, topic: Topic, change: NumberChange, **facts: bool) -> None:
        subject = Subject("parcel", change.parcel_id)
        self._tools.outbox.enqueue(topic, {"change_id": str(change.id), **facts}, subject=subject)
