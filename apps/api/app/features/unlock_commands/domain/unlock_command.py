from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from hmac import compare_digest
from uuid import UUID

from app.features.unlock_commands.domain.errors import (
    AnswerMismatchError,
    InvalidUnlockCommandError,
    NotSentError,
)
from app.features.unlock_commands.domain.events import (
    DoorStateQueryDue,
    MaintenanceCaseRequired,
    UnexpectedDoorOpening,
    UnlockEvent,
    UnlockSettled,
)
from app.features.unlock_commands.domain.times import require_aware, require_positive

MIN_NONCE_BYTES = 16


class UnlockStatus(str, Enum):
    REQUESTED = "requested"
    SENT = "sent"
    ACKED = "acked"
    DOOR_OPENED = "door_opened"
    DOOR_CLOSED = "door_closed"
    FAILED = "failed"
    OUTCOME_UNKNOWN = "outcome_unknown"
    TIMED_OUT = "timed_out"


class UnlockReason(str, Enum):
    PAID_RELEASE = "paid_release"
    PHONE_UNLOCK = "phone_unlock"
    SERVICE = "service"
    OVERRIDE = "override"


class DeviceReport(str, Enum):
    ACKNOWLEDGED = "acknowledged"
    DOOR_OPENED = "door_opened"
    DOOR_CLOSED = "door_closed"
    LOCK_DID_NOT_MOVE = "lock_did_not_move"


class DoorHistory(str, Enum):
    """What the controller says it did with this one command, not merely how the door is now."""

    OPENED = "opened"
    OPENED_AND_CLOSED = "opened_and_closed"
    LOCK_DID_NOT_MOVE = "lock_did_not_move"
    NEVER_ACTED = "never_acted"
    UNDECIDED = "undecided"


class Disposition(str, Enum):
    MOVED = "moved"
    UNCHANGED = "unchanged"


_AWAITING_DEVICE = frozenset({UnlockStatus.SENT, UnlockStatus.ACKED})
_MOVES = {
    (UnlockStatus.SENT, DeviceReport.ACKNOWLEDGED): UnlockStatus.ACKED,
    (UnlockStatus.SENT, DeviceReport.DOOR_OPENED): UnlockStatus.DOOR_OPENED,
    (UnlockStatus.ACKED, DeviceReport.DOOR_OPENED): UnlockStatus.DOOR_OPENED,
    (UnlockStatus.SENT, DeviceReport.LOCK_DID_NOT_MOVE): UnlockStatus.FAILED,
    (UnlockStatus.ACKED, DeviceReport.LOCK_DID_NOT_MOVE): UnlockStatus.FAILED,
    (UnlockStatus.DOOR_OPENED, DeviceReport.DOOR_CLOSED): UnlockStatus.DOOR_CLOSED,
}
_NOT_OPENED = frozenset({UnlockStatus.FAILED, UnlockStatus.TIMED_OUT})
_SETTLED = frozenset(
    {
        UnlockStatus.DOOR_OPENED,
        UnlockStatus.DOOR_CLOSED,
        UnlockStatus.FAILED,
        UnlockStatus.TIMED_OUT,
    }
)


@dataclass(frozen=True)
class Outcome:
    disposition: Disposition
    events: tuple[UnlockEvent, ...] = ()


_UNCHANGED = Outcome(Disposition.UNCHANGED)


@dataclass(frozen=True)
class UnlockOrder:
    """One door. Opening several takes several commands, each counted by the rate cap."""

    device_id: UUID
    compartment_id: UUID
    reason: UnlockReason
    idempotency_key: str
    parcel_id: UUID | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.compartment_id, UUID):
            raise InvalidUnlockCommandError("a command opens exactly one compartment")
        if not self.idempotency_key:
            raise InvalidUnlockCommandError("a command needs an idempotency key")


@dataclass
class UnlockCommand:
    id: UUID
    order: UnlockOrder
    nonce: bytes = field(repr=False)
    requested_at: datetime
    expires_at: datetime
    status: UnlockStatus = UnlockStatus.REQUESTED
    sent_at: datetime | None = None
    settled_at: datetime | None = None
    unknown_since: datetime | None = None
    closed_since_unknown: bool = False
    case_raised: bool = False

    def __post_init__(self) -> None:
        require_aware(self.requested_at)
        require_aware(self.expires_at)
        if len(self.nonce) < MIN_NONCE_BYTES:
            raise InvalidUnlockCommandError("the nonce is too short")
        if self.expires_at <= self.requested_at:
            raise InvalidUnlockCommandError("the command would never be valid")

    @property
    def is_unresolved(self) -> bool:
        return self.status not in _SETTLED

    def mark_sent(self, now: datetime) -> Outcome:
        """Commit this before transmitting, so a crash leaves a command that is asked about."""
        require_aware(now)
        if self.status is not UnlockStatus.REQUESTED:
            return _UNCHANGED
        if now >= self.expires_at:
            return self._move(UnlockStatus.TIMED_OUT, now)
        self.sent_at = now
        return self._move(UnlockStatus.SENT, now)

    def record_report(self, report: DeviceReport, nonce: bytes, received_at: datetime) -> Outcome:
        self._require_own_answer(nonce, received_at)
        if self.status is UnlockStatus.OUTCOME_UNKNOWN:
            self.closed_since_unknown |= report is DeviceReport.DOOR_CLOSED
            return Outcome(Disposition.UNCHANGED, (DoorStateQueryDue(self.id),))
        if report is DeviceReport.DOOR_OPENED and self.status in _NOT_OPENED:
            return Outcome(Disposition.UNCHANGED, (UnexpectedDoorOpening(self.id),))
        target = _MOVES.get((self.status, report))
        if target is None:
            return _UNCHANGED
        if self.status in _AWAITING_DEVICE and received_at >= self.expires_at:
            return self._lose_track(received_at)
        return self._move(target, received_at)

    def stop_waiting(self, now: datetime, answer_wait: timedelta) -> Outcome:
        require_aware(now)
        require_positive(answer_wait)
        if self.status not in _AWAITING_DEVICE or self.sent_at is None:
            return _UNCHANGED
        if now < self.sent_at + answer_wait:
            return _UNCHANGED
        return self._lose_track(now)

    def check_unknown_deadline(self, now: datetime, deadline: timedelta) -> Outcome:
        require_aware(now)
        require_positive(deadline)
        if self.status is not UnlockStatus.OUTCOME_UNKNOWN or self.unknown_since is None:
            return _UNCHANGED
        if self.case_raised or now < self.unknown_since + deadline:
            return _UNCHANGED
        self.case_raised = True
        return Outcome(Disposition.UNCHANGED, (MaintenanceCaseRequired(self.id),))

    def apply_door_history(
        self,
        history: DoorHistory,
        nonce: bytes,
        asked_at: datetime,
        answered_at: datetime,
        clock_skew: timedelta,
    ) -> Outcome:
        """A device that never acted settles this only if we asked after the command had expired.

        The device may still act on a delayed command between our question and its expiry.
        """
        require_aware(asked_at)
        self._require_own_answer(nonce, answered_at)
        if clock_skew < timedelta(0) or asked_at > answered_at:
            raise InvalidUnlockCommandError("the times of the answer make no sense")
        if self.status is not UnlockStatus.OUTCOME_UNKNOWN:
            return _UNCHANGED
        if history is DoorHistory.OPENED_AND_CLOSED or (
            history is DoorHistory.OPENED and self.closed_since_unknown
        ):
            return self._move(UnlockStatus.DOOR_CLOSED, answered_at)
        if history is DoorHistory.OPENED:
            return self._move(UnlockStatus.DOOR_OPENED, answered_at)
        if history is DoorHistory.LOCK_DID_NOT_MOVE:
            return self._move(UnlockStatus.FAILED, answered_at)
        if history is DoorHistory.NEVER_ACTED and asked_at >= self.expires_at + clock_skew:
            return self._move(UnlockStatus.TIMED_OUT, answered_at)
        return _UNCHANGED

    def _require_own_answer(self, nonce: bytes, at: datetime) -> None:
        require_aware(at)
        if not compare_digest(nonce, self.nonce):
            raise AnswerMismatchError("the answer is about another command")
        if self.status is UnlockStatus.REQUESTED:
            raise NotSentError("the command was never sent")

    def _lose_track(self, now: datetime) -> Outcome:
        self.unknown_since = now
        self.status = UnlockStatus.OUTCOME_UNKNOWN
        return Outcome(Disposition.MOVED, (DoorStateQueryDue(self.id),))

    def _move(self, target: UnlockStatus, now: datetime) -> Outcome:
        first_settlement = target in _SETTLED and self.settled_at is None
        self.status = target
        if not first_settlement:
            return Outcome(Disposition.MOVED)
        self.settled_at = now
        return Outcome(Disposition.MOVED, (UnlockSettled(self.id, target.value),))
