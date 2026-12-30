from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum
from typing import Final, Literal, cast
from uuid import UUID

from easylocker_rules import Decision
from easylocker_rules.custody import Flag, MovementKind, Reason, Side

ServerFlag = (
    Flag
    | Literal[
        "AFTER_GAP",
        "STATED_TIME_SUSPECT",
        "CLAIM_NOT_COUNTED",
        "VISIT_NOT_COUNTED",
        "REFUSAL_NOT_COUNTED",
        "AFTER_CANCEL",
        "AS_CORRECTED",
    ]
)
WhyNotDone = Reason | Literal["UNKNOWN_PARCEL", "WAITING_FOR_HOLDER", "GAP_CLOSED", "TOO_FAR_AHEAD"]
"""Everything a device may be told about a record that did not simply go through."""
Became = Literal[
    "RECEIVED", "APPLIED", "DUPLICATE", "PENDING", "CONFLICT", "QUARANTINED", "RESOLVED"
]
UNKNOWN_PARCEL: Final = "UNKNOWN_PARCEL"
WAITING_FOR_HOLDER: Final = "WAITING_FOR_HOLDER"
GAP_CLOSED: Final = "GAP_CLOSED"
TOO_FAR_AHEAD: Final = "TOO_FAR_AHEAD"


class AppliedState(str, Enum):
    RECEIVED = "received"
    APPLIED = "applied"
    DUPLICATE = "duplicate"
    PENDING = "pending"
    CONFLICT = "conflict"
    QUARANTINED = "quarantined"
    RESOLVED = "resolved"

    @property
    def told(self) -> Became:
        return cast(Became, self.value.upper())


_STATES = {
    "APPLY": AppliedState.APPLIED,
    "DUPLICATE": AppliedState.DUPLICATE,
    "PENDING": AppliedState.PENDING,
    "CONFLICT": AppliedState.CONFLICT,
    "QUARANTINED": AppliedState.QUARANTINED,
}


def as_told(decision: Decision) -> Became:
    return _STATES[decision.outcome].told


@dataclass(frozen=True)
class EventOutcome:
    """What became of one stored event. The event itself never changes.

    own_flags are what the server found around the rule. They survive every later judgement.
    previous_effective_at is what the rule was given, and is given again when the event waited.
    """

    event_id: UUID
    received_at: datetime
    state: AppliedState = AppliedState.RECEIVED
    reason: WhyNotDone | None = None
    flags: tuple[str, ...] = ()
    own_flags: tuple[ServerFlag, ...] = ()
    movement: MovementKind | None = None
    reported_by: Side | None = None
    parcel_id: UUID | None = None
    handover_id: UUID | None = None
    previous_effective_at: datetime | None = None
    effective_at: datetime | None = None
    judged_at: datetime | None = None
    applied_at: datetime | None = None
    awaiting_confirmation: bool = False
    confirmed_at: datetime | None = None

    def decided(
        self, decision: Decision, now: datetime, *, parcel_known: bool = True
    ) -> "EventOutcome":
        if self.state not in (AppliedState.RECEIVED, AppliedState.PENDING):
            raise ValueError("this event already has its outcome")
        reason: WhyNotDone | None = decision.reason
        if decision.outcome == "PENDING":
            reason = WAITING_FOR_HOLDER if parcel_known else UNKNOWN_PARCEL
        applied = decision.outcome == "APPLY"
        return replace(
            self,
            state=_STATES[decision.outcome],
            reason=reason,
            flags=_merged(self.own_flags, decision.flags),
            movement=decision.movement,
            reported_by=decision.reported_by,
            judged_at=now,
            applied_at=now if applied else None,
            awaiting_confirmation=applied and "UNCONFIRMED" in decision.flags,
        )

    def confirmed(self, now: datetime) -> "EventOutcome":
        if self.confirmed_at is not None:
            return self
        return replace(self, awaiting_confirmation=False, confirmed_at=now)

    def reopened(self) -> "EventOutcome":
        """The hand-off it waited for has come after all, and no person has decided yet."""
        if (self.state, self.reason) != (AppliedState.CONFLICT, "NOT_HOLDER"):
            raise ValueError("only an event that waited in vain is judged again")
        return replace(self, state=AppliedState.PENDING)

    def settled(self) -> "EventOutcome":
        """A person decided. `reason` keeps saying what the problem was."""
        if self.state not in (AppliedState.CONFLICT, AppliedState.QUARANTINED):
            raise ValueError("only a refused event is settled by a person")
        return replace(self, state=AppliedState.RESOLVED)


def _merged(own: Sequence[str], judged: Sequence[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys((*own, *judged)))
