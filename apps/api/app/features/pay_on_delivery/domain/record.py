"""What a recipient owes the seller at the hand-over, and what became of it. The money goes from
the recipient to the seller's own till. Nothing here holds it, counts it or moves it."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, StaleVersion, ValidationFailed
from app.shared.money import Money


class CodStatus(str, Enum):
    EXPECTED = "EXPECTED"
    CLAIMED_PAID = "CLAIMED_PAID"
    CONFIRMED = "CONFIRMED"
    DISPUTED = "DISPUTED"
    WAIVED = "WAIVED"


class ConfirmedBy(str, Enum):
    """Where a confirmation came from. A field device is not among them."""

    SELLER_SESSION = "seller_session"
    SELLER_USSD = "seller_ussd"
    TILL_INTEGRATION = "till_integration"


class WaiveReason(str, Enum):
    PAID_ANOTHER_WAY = "PAID_ANOTHER_WAY"
    AGREED_WITH_RECIPIENT = "AGREED_WITH_RECIPIENT"
    WRONG_AMOUNT = "WRONG_AMOUNT"
    OTHER = "OTHER"


class Step(str, Enum):
    """What happens, in this order, while a recipient's claim has no answer."""

    REMIND_SELLER = "remind_seller"
    TELL_RECIPIENT = "tell_recipient"
    GIVE_TO_SUPPORT = "give_to_support"


@dataclass(frozen=True)
class AnswerTimes:
    """Counted from the moment the server heard of the claim."""

    remind_seller: timedelta
    tell_recipient: timedelta
    give_to_support: timedelta


UNSETTLED = (CodStatus.EXPECTED, CodStatus.CLAIMED_PAID, CodStatus.DISPUTED)


@dataclass
class CodRecord:
    """The payee is the seller's till as it was at booking, and never changes. It is None only on
    a parcel that was booked before tills were kept."""

    id: UUID
    parcel_id: UUID
    seller_id: UUID
    expected: Money
    payee_till: str | None = field(repr=False)
    status: CodStatus
    version: int
    created_at: datetime
    updated_at: datetime
    claimed_at: datetime | None = None
    claim_event_id: UUID | None = None
    seller_reminded_at: datetime | None = None
    recipient_told_at: datetime | None = None
    with_support_since: datetime | None = None
    confirmed_at: datetime | None = None
    confirmed_by_kind: ConfirmedBy | None = None
    confirmed_by: UUID | None = None
    disputed_at: datetime | None = None
    disputed_by: UUID | None = None
    waived_at: datetime | None = None
    waived_by: UUID | None = None
    waive_reason: WaiveReason | None = None
    waive_note: str | None = field(default=None, repr=False)

    @classmethod
    def expect(
        cls,
        parcel_id: UUID,
        seller_id: UUID,
        expected: Money,
        payee_till: str | None,
        now: datetime,
    ) -> "CodRecord":
        if not expected.amount:
            raise ValueError("nothing is expected for this parcel")
        return cls(
            id=uuid4(),
            parcel_id=parcel_id,
            seller_id=seller_id,
            expected=expected,
            payee_till=payee_till,
            status=CodStatus.EXPECTED,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def awaits_answer(self) -> bool:
        return self.status is CodStatus.CLAIMED_PAID

    @property
    def was_told_to_wait(self) -> bool:
        return self.recipient_told_at is not None

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def claim_paid(self, event_id: UUID, now: datetime) -> bool:
        """The recipient says so. It proves nothing and releases nothing. A repeated claim, and
        one that comes after the seller's answer, changes nothing."""
        if self.status is not CodStatus.EXPECTED:
            return False
        self.status = CodStatus.CLAIMED_PAID
        self.claimed_at = now
        self.claim_event_id = event_id
        self._touch(now)
        return True

    def confirm(self, kind: ConfirmedBy, by: UUID, now: datetime) -> None:
        self._require(CodStatus.EXPECTED, CodStatus.CLAIMED_PAID)
        self.status = CodStatus.CONFIRMED
        self.confirmed_at, self.confirmed_by_kind, self.confirmed_by = now, kind, by
        self._touch(now)

    def dispute(self, by: UUID, now: datetime) -> None:
        """The seller did not receive what the recipient says they paid."""
        self._require(CodStatus.CLAIMED_PAID)
        self.status = CodStatus.DISPUTED
        self.disputed_at, self.disputed_by = now, by
        self._touch(now)

    def waive(self, reason: WaiveReason, note: str, by: UUID, now: datetime) -> None:
        """The seller lets the parcel go without this payment."""
        self._require(*UNSETTLED)
        if reason is WaiveReason.OTHER and not note.strip():
            raise ValidationFailed("Say why in a few words.", code="reason_required")
        self.status = CodStatus.WAIVED
        self.waived_at, self.waived_by = now, by
        self.waive_reason, self.waive_note = reason, note.strip() or None
        self._touch(now)

    def chase(self, times: AnswerTimes, now: datetime) -> list[Step]:
        """The steps that became due, each one once. They are notes beside the record, so its
        version stays: an open screen of the seller does not go stale because of a reminder."""
        if not self.awaits_answer or self.claimed_at is None:
            return []
        waited, steps = now - self.claimed_at, []
        if self.seller_reminded_at is None and waited >= times.remind_seller:
            self.seller_reminded_at = now
            steps.append(Step.REMIND_SELLER)
        if self.recipient_told_at is None and waited >= times.tell_recipient:
            self.recipient_told_at = now
            steps.append(Step.TELL_RECIPIENT)
        if self.with_support_since is None and waited >= times.give_to_support:
            self.with_support_since = now
            steps.append(Step.GIVE_TO_SUPPORT)
        return steps

    def snapshot(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "parcel_id": str(self.parcel_id),
            "expected": str(self.expected.amount),
            "currency": self.expected.currency,
            "reason": self.waive_reason.value if self.waive_reason else None,
        }

    def _require(self, *statuses: CodStatus) -> None:
        if self.status not in statuses:
            raise Conflict(
                _WHY_NOT[self.status],
                code="not_possible_in_this_state",
                details={"status": self.status.value},
            )

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


_WHY_NOT = {
    CodStatus.EXPECTED: "Nobody has said that this was paid.",
    CodStatus.CONFIRMED: "This payment was already confirmed.",
    CodStatus.DISPUTED: "You said that this was not received. You can still waive it.",
    CodStatus.WAIVED: "This payment was already waived.",
}
