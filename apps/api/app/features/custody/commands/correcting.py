from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.features.custody.commands.applier import Applier
from app.features.custody.commands.our_word import OurWord
from app.features.custody.domain.chain import ChainLink
from app.features.custody.domain.correction import Correction
from app.features.custody.policy import CustodyPolicy
from app.features.custody.ports import (
    Answering,
    Chain,
    Corrections,
    Evidence,
    KnownHolders,
    LockedParcel,
    MovementRefusedError,
    Outcomes,
    Parcels,
    TwoPeople,
    WordsOfOurs,
)
from app.shared.errors import Conflict, NotFound, Unauthenticated, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved, own_parcel
from easylocker_rules import Decision, Holder


@dataclass(frozen=True)
class WriteCorrection:
    """to_holder is whoever has the parcel now, by the evidence."""

    parcel_id: UUID
    to_holder: Holder
    happened_at: datetime
    evidence: str = field(repr=False)
    recipient_agrees: bool = False
    corrects_last_handoff: bool = False
    """The newest hand-off on record is itself wrong, so this may have happened before it."""


@dataclass(frozen=True)
class ApplyCorrection:
    correction_id: UUID
    version: int
    approval_id: UUID


class Correcting:
    """Writes down who really has a parcel when the record that said so is lost, was refused for
    good or never existed. It takes two people, and it only adds to the chain."""

    def __init__(
        self,
        context: RequestContext,
        parcels: Parcels,
        outcomes: Outcomes,
        chain: Chain,
        corrections: Corrections,
        holders: KnownHolders,
        two_people: TwoPeople,
        applier: Applier,
        savepoint: Callable[[], AbstractContextManager[object]],
        audit: AuditTrail,
        policy: CustodyPolicy,
        uninvolved: Uninvolved,
        answering: Answering,
        words: WordsOfOurs,
        our_word: OurWord,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._outcomes = outcomes
        self._chain = chain
        self._corrections = corrections
        self._holders = holders
        self._two_people = two_people
        self._applier = applier
        self._savepoint = savepoint
        self._audit = audit
        self._policy = policy
        self._uninvolved = uninvolved
        self._answering = answering
        self._words = words
        self._our_word = our_word

    def permit(self) -> None:
        self._policy.resolve_exceptions(self._context.actor)

    def write(self, command: WriteCorrection) -> UUID:
        """Changes nothing yet. The second person approves this record, and so exactly this."""
        self.permit()
        parcel, person = self._parcel(command.parcel_id), self._person()
        self._uninvolved.require(Subject("parcel", command.parcel_id), person)
        if command.to_holder.id == str(person):
            raise own_parcel()
        if command.to_holder.kind in ("RIDER", "LOCATION") and not self._holders.exists(
            command.to_holder
        ):
            raise NotFound("There is no such rider or location.", code="holder_not_found")
        correction = Correction.write(
            command.parcel_id,
            parcel.holder,
            command.to_holder,
            command.happened_at,
            command.evidence,
            person,
            self._context.now(),
            recipient_agrees=command.recipient_agrees,
            undoes=self._words.lock_latest(command.parcel_id)
            if parcel.holder.kind == "RECIPIENT"
            else None,
        )
        self._require_possible(correction, parcel, but_the_last=command.corrects_last_handoff)
        self._corrections.add(correction)
        self._record(
            "custody.correction_written",
            correction,
            corrects_last_handoff=command.corrects_last_handoff,
            taker_has_no_device=not self._holders.has_a_phone(command.to_holder),
        )
        return correction.id

    def apply(self, command: ApplyCorrection) -> None:
        self.permit()
        person, now = self._person(), self._context.now()
        correction = self._corrections.lock(command.correction_id)
        if correction is None:
            raise NotFound("Correction not found.")
        self._outcomes.lock_parcel(correction.parcel_id)
        parcel = self._parcel(correction.parcel_id)
        moved_on = self._chain.moved_since(correction.parcel_id, correction.created_at)
        correction.apply(command.version, parcel.holder, person, now, moved_on=moved_on)
        people = self._two_people.correcting(correction.id, command.approval_id)
        sides = {correction.from_holder.id, correction.to_holder.id}
        if sides & {str(one) for one in (*people, person)}:
            raise own_parcel()
        self._uninvolved.require(Subject("parcel", correction.parcel_id), *people, person)
        self._move(parcel, correction, person, now)
        self._corrections.save(correction, command.version)
        self._record("custody.corrected", correction)
        self._answering.tell(correction.to_holder)
        if correction.to_holder.kind == "RECIPIENT":
            giver = correction.from_holder
            wrote = (correction.written_by, *people, person)
            self._our_word.given(correction.parcel_id, correction.id, giver, wrote)
        elif correction.undoes_a_delivery:
            parcel.go_on(correction.id)
            self._our_word.undo(correction.parcel_id, correction.to_holder)
        self._applier.recheck(correction.parcel_id)

    def _require_possible(
        self, correction: Correction, parcel: LockedParcel, *, but_the_last: bool
    ) -> None:
        if correction.happened_at < parcel.booked_at:
            raise ValidationFailed("The parcel was not booked yet then.", code="before_the_booking")
        last = self._chain.last_certain(correction.parcel_id, but_the_last=but_the_last)
        if last is not None and correction.happened_at < last:
            raise ValidationFailed(
                "It changed hands after that, and both sides recorded it. If that record is wrong,"
                " say so.",
                code="before_the_last_handoff",
            )

    def _move(
        self, parcel: LockedParcel, correction: Correction, person: UUID, now: datetime
    ) -> None:
        """No device reported it, so the correction itself stands where a device would."""
        decision = Decision("APPLY", movement=correction.movement, reported_by="RECEIVING")
        try:
            with self._savepoint():
                parcel.apply(
                    correction.event,
                    decision,
                    device_id=correction.id,
                    effective_at=correction.happened_at,
                    evidence=Evidence(decided_by_person=True),
                    cause_id=correction.id,
                )
                self._chain.add(
                    ChainLink.corrective(
                        correction.parcel_id,
                        correction.from_holder,
                        correction.to_holder,
                        (correction.id,),
                        person,
                        now,
                        handover_id=correction.id,
                        occurred_at=correction.happened_at,
                        correction_id=correction.id,
                    )
                )
        except MovementRefusedError as refused:
            raise Conflict(
                f"The parcel's own rules refuse this movement ({refused.refusal}).",
                code="movement_refused",
            ) from None

    def _parcel(self, parcel_id: UUID) -> LockedParcel:
        parcel = self._parcels.lock(parcel_id)
        if parcel is None:
            raise NotFound("Parcel not found.")
        return parcel

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        return actor.id

    def _record(self, action: str, correction: Correction, **more: bool) -> None:
        self._audit.record(
            AuditRecord(
                action,
                Subject("custody_correction", correction.id),
                {**correction.snapshot(), **more},
                version=correction.version,
            )
        )
