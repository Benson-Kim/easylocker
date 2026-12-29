from dataclasses import dataclass, field
from uuid import UUID

from app.features.holds.domain.hold import (
    AskedWayOut,
    Authority,
    Grounds,
    Hold,
    HoldScope,
    HoldStatus,
    HoldStep,
    WayOut,
    already_on_hold,
)
from app.features.holds.events import HOLD_CHANGED
from app.features.holds.policy import HoldPolicy
from app.features.holds.ports import HoldRules, Holds, SubjectCard, Subjects
from app.shared.errors import AskerLeft, Conflict, NotFound, Unauthenticated
from app.shared.fresh import require_fresh_sign_in
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import own_parcel


@dataclass(frozen=True)
class PlaceHold:
    scope: HoldScope
    subject_id: UUID | None
    grounds: Grounds
    note: str = field(repr=False)


@dataclass(frozen=True)
class HoldDecision:
    hold_id: UUID
    version: int
    note: str = field(repr=False)


@dataclass(frozen=True)
class AskHandOver(HoldDecision):
    authority: Authority
    may_tell: bool


class HoldCommands:
    def __init__(
        self,
        context: RequestContext,
        holds: Holds,
        subjects: Subjects,
        rules: HoldRules,
        audit: AuditTrail,
        outbox: Outbox,
        policy: HoldPolicy,
    ) -> None:
        self._context = context
        self._holds = holds
        self._subjects = subjects
        self._rules = rules
        self._audit = audit
        self._outbox = outbox
        self._policy = policy

    def permit(self) -> None:
        self._policy.manage(self._context.actor)

    def permit_deciding(self) -> None:
        self._policy.decide(self._context.actor)

    def place(self, command: PlaceHold) -> Hold:
        self.permit()
        now = self._context.now()
        if command.subject_id is not None and command.scope is not HoldScope.EVERYTHING:
            card = self._card(command.scope, command.subject_id)
            if card.has_ended:
                raise Conflict("This parcel is not with us any more.", code="parcel_has_ended")
        at_once = command.scope is HoldScope.PARCEL
        within = self._rules.agree_within(now) if at_once else self._rules.request_valid_for(now)
        hold = Hold.place(
            command.scope, command.subject_id, command.grounds, self._person(), within, now
        )
        self._clear_the_way(command)
        self._holds.add(hold)
        self._written(hold, HoldStep.PLACED, command.note, was_in_force=False)
        return hold

    def agree(self, command: HoldDecision) -> Hold:
        """The second person for one parcel may be anybody who can place a hold. What stops more
        takes somebody of operations with a recent sign-in."""
        self.permit()
        hold = self._at_version(command)
        now, was_in_force = self._context.now(), hold.is_in_force
        if hold.scope is not HoldScope.PARCEL:
            self.permit_deciding()
            require_fresh_sign_in(self._context, self._rules.fresh_for(now))
        hold.agree(self._person(), self._rules.review_every(now), now)
        self._require_still_here(hold.placed_by)
        return self._saved(hold, command, HoldStep.AGREED, was_in_force=was_in_force)

    def decline(self, command: HoldDecision) -> Hold:
        self.permit()
        hold = self._at_version(command)
        self._require_uninvolved(hold)
        stopped = hold.is_in_force
        hold.decline(self._person(), self._context.now())
        return self._saved(hold, command, HoldStep.LIFTED if stopped else HoldStep.DECLINED)

    def review(self, command: HoldDecision) -> Hold:
        self.permit()
        hold = self._at_version(command)
        now = self._context.now()
        hold.review(self._rules.review_every(now), now)
        return self._saved(hold, command, HoldStep.REVIEWED)

    def ask_to_lift(self, command: HoldDecision) -> Hold:
        self.permit()
        hold = self._at_version(command)
        self._require_uninvolved(hold)
        hold.ask_way_out(AskedWayOut(WayOut.LIFT, self._person(), self._context.now()))
        return self._saved(hold, command, HoldStep.ASKED_TO_LIFT)

    def ask_to_hand_over(self, command: AskHandOver) -> Hold:
        self.permit()
        hold = self._at_version(command)
        self._require_uninvolved(hold)
        hold.ask_way_out(
            AskedWayOut(
                WayOut.HAND_OVER,
                self._person(),
                self._context.now(),
                command.authority,
                command.may_tell,
            )
        )
        self._require_with_us(hold)
        return self._saved(hold, command, HoldStep.ASKED_TO_HAND_OVER)

    def take_back(self, command: HoldDecision) -> Hold:
        self.permit()
        hold = self._at_version(command)
        hold.take_back_way_out(self._context.now())
        return self._saved(hold, command, HoldStep.TAKEN_BACK)

    def agree_way_out(self, command: HoldDecision) -> Hold:
        self.permit_deciding()
        now = self._context.now()
        require_fresh_sign_in(self._context, self._rules.fresh_for(now))
        hold = self._at_version(command)
        self._require_uninvolved(hold)
        hold.agree_way_out(self._person(), self._rules.review_every(now), now)
        asked = hold.way_out
        if asked is None:
            raise AssertionError("what was agreed to is kept")
        self._require_still_here(asked.asked_by)
        if asked.way is WayOut.HAND_OVER:
            self._require_with_us(hold)
            self._end_parcel(hold)
        step = HoldStep.LIFTED if asked.way is WayOut.LIFT else HoldStep.HANDED_OVER
        return self._saved(hold, command, step)

    def tell(self, command: HoldDecision) -> Hold:
        self.permit_deciding()
        hold = self._at_version(command)
        hold.tell(self._person(), self._context.now())
        self._end_parcel(hold)
        return self._saved(hold, command, HoldStep.TOLD)

    def _clear_the_way(self, command: PlaceHold) -> None:
        """A request that nobody agreed to in time does not stand in the way of a new one."""
        earlier = self._holds.open_about(command.scope, command.subject_id)
        if earlier is None:
            return
        now = self._context.now()
        if earlier.status is not HoldStatus.ASKED or earlier.due_at > now:
            raise already_on_hold()
        before = earlier.version
        earlier.lapse(now)
        self._holds.save(earlier, before)

    def _end_parcel(self, hold: Hold) -> None:
        """What a late phone reported in between may have ended the parcel already. Support has a
        task about it then, and the record of who took the goods stays with the hold."""
        if hold.status is not HoldStatus.CLOSED or hold.subject_id is None:
            return
        if not self._card(hold.scope, hold.subject_id).has_ended:
            self._subjects.end_with_authority(hold.subject_id, hold.id)

    def _require_with_us(self, hold: Hold) -> None:
        if hold.subject_id is None:
            return
        card = self._card(hold.scope, hold.subject_id)
        if card.has_ended or not card.is_with_us:
            raise Conflict("We do not have this parcel.", code="parcel_not_with_us")

    def _require_uninvolved(self, hold: Hold) -> None:
        if hold.subject_id is None:
            return
        card = self._subjects.hold(hold.scope, hold.subject_id)
        carries_it = card is not None and card.with_person == self._person()
        if carries_it or self._subjects.is_own(hold.scope, hold.subject_id, self._person()):
            raise own_parcel()

    def _require_still_here(self, person_id: UUID) -> None:
        if not self._rules.still_manages(person_id):
            raise AskerLeft

    def _card(self, scope: HoldScope, subject_id: UUID) -> SubjectCard:
        card = self._subjects.hold(scope, subject_id)
        if card is None:
            raise NotFound("There is no such parcel, seller or place.", code="subject_not_found")
        return card

    def _at_version(self, command: HoldDecision) -> Hold:
        hold = self._holds.find_locked(command.hold_id)
        if hold is None:
            raise NotFound("Hold not found.")
        hold.require_version(command.version)
        return hold

    def _saved(
        self, hold: Hold, command: HoldDecision, step: HoldStep, *, was_in_force: bool = True
    ) -> Hold:
        self._holds.save(hold, command.version)
        self._written(hold, step, command.note, was_in_force=was_in_force)
        return hold

    def _written(self, hold: Hold, step: HoldStep, text: str, *, was_in_force: bool) -> None:
        self._holds.note(hold, step, self._person(), text, self._context.now())
        about = Subject("hold", hold.id)
        action = f"hold.{step.value}"
        self._audit.record(AuditRecord(action, about, hold.snapshot(), version=hold.version))
        if hold.is_in_force != was_in_force and hold.status is not HoldStatus.CLOSED:
            self._outbox.enqueue(HOLD_CHANGED, {}, subject=about)

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Unauthenticated
        return self._context.actor.id
