"""What a recipient owes the seller at the hand-over, and what became of it. The money goes from
the recipient to the seller's own till. Nothing here holds it, counts it or moves it."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.pay_on_delivery.domain.payee import Payee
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


class Channel(str, Enum):
    """How a message left us. A line in a log is none."""

    SMS = "sms"
    WHATSAPP = "whatsapp"
    PUSH = "push"


class WaiveReason(str, Enum):
    PAID_ANOTHER_WAY = "PAID_ANOTHER_WAY"
    AGREED_WITH_RECIPIENT = "AGREED_WITH_RECIPIENT"
    WRONG_AMOUNT = "WRONG_AMOUNT"
    OTHER = "OTHER"


class Settlement(str, Enum):
    """How support found the money of a parcel that ended without a delivery."""

    PAID_BACK = "PAID_BACK"
    NOTHING_WAS_PAID = "NOTHING_WAS_PAID"
    AGREED_BETWEEN_THEM = "AGREED_BETWEEN_THEM"
    NOT_RECOVERED = "NOT_RECOVERED"


class Step(str, Enum):
    """What happens by itself. The first four, in this order, while a recipient's claim has no
    answer. The last two once the parcel ended without a delivery and the money may be with the
    seller."""

    REMIND_SELLER = "remind_seller"
    TELL_RECIPIENT = "tell_recipient"
    GIVE_TO_SUPPORT = "give_to_support"
    END_WAIT = "end_wait"
    OPEN_SETTLEMENT = "open_settlement"
    SETTLEMENT_TO_SUPPORT = "settlement_to_support"


@dataclass(frozen=True)
class AnswerTimes:
    """The first four are counted from the moment the server heard of the claim, the last from the
    moment the settlement was opened."""

    remind_seller: timedelta
    tell_recipient: timedelta
    give_to_support: timedelta
    end_wait: timedelta
    settlement_to_support: timedelta


UNSETTLED = (CodStatus.EXPECTED, CodStatus.CLAIMED_PAID, CodStatus.DISPUTED)


@dataclass
class CodRecord:
    """The payee is the seller's as it was at booking, and never changes. It is None only on
    a parcel that was booked before payees were kept."""

    id: UUID
    parcel_id: UUID
    seller_id: UUID
    expected: Money
    payee: Payee | None = field(repr=False)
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
    claims: int = 0
    claim_made_at: datetime | None = None
    seller_asked_at: datetime | None = None
    seller_asked_by: Channel | None = None
    seller_ask_failed_at: datetime | None = None
    wait_ended_at: datetime | None = None
    to_settle_since: datetime | None = None
    settlement_with_support_since: datetime | None = None
    repaid_at: datetime | None = None
    repaid_by: UUID | None = None
    settled_at: datetime | None = None
    settled_by: UUID | None = None
    settlement: Settlement | None = None
    settlement_note: str | None = field(default=None, repr=False)

    @classmethod
    def expect(
        cls,
        parcel_id: UUID,
        seller_id: UUID,
        expected: Money,
        payee: Payee | None,
        now: datetime,
    ) -> "CodRecord":
        if not expected.amount:
            raise ValueError("nothing is expected for this parcel")
        return cls(
            id=uuid4(),
            parcel_id=parcel_id,
            seller_id=seller_id,
            expected=expected,
            payee=payee,
            status=CodStatus.EXPECTED,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def awaits_answer(self) -> bool:
        return self.status is CodStatus.CLAIMED_PAID

    @property
    def holds_time_still(self) -> bool:
        """The recipient waits for the seller, and that wait has not lasted too long yet."""
        return self.awaits_answer and self.wait_ended_at is None

    @property
    def was_told_to_wait(self) -> bool:
        return self.recipient_told_at is not None

    @property
    def was_received(self) -> bool:
        """By the seller's own word."""
        elsewhere = self.waive_reason is WaiveReason.PAID_ANOTHER_WAY
        return self.status is CodStatus.CONFIRMED or elsewhere

    @property
    def may_be_with_the_seller(self) -> bool:
        """Somebody said it was paid. What the seller answered since does not undo that."""
        return self.was_received or self.claimed_at is not None

    @property
    def is_to_settle(self) -> bool:
        return self.to_settle_since is not None and self.settled_at is None

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def claim_paid(self, event_id: UUID, made_at: datetime, max_claims: int, now: datetime) -> bool:
        """The recipient says so. It proves nothing and releases nothing. After the seller said
        that no money came it can be said again, up to max_claims times in all, and the seller is
        asked again from the start. Any other repeat changes nothing. made_at is what the device
        says. It is shown, and no time is counted from it."""
        again = self.status is CodStatus.DISPUTED and self.claims < max_claims
        if self.status is not CodStatus.EXPECTED and not again:
            return False
        self.status = CodStatus.CLAIMED_PAID
        self.claims += 1
        self.claimed_at = now
        self.claim_made_at = min(made_at, now)
        self.claim_event_id = event_id
        self.seller_asked_at = self.seller_asked_by = self.seller_ask_failed_at = None
        self.seller_reminded_at = self.recipient_told_at = None
        self.with_support_since = self.wait_ended_at = None
        self._touch(now)
        return True

    def seller_was_asked(self, claim: int, channel: Channel, now: datetime) -> bool:
        """A provider took the message for one of the people who can answer. The first counts."""
        if claim != self.claims or self.seller_asked_at is not None:
            return False
        self.seller_asked_at, self.seller_asked_by = now, channel
        self.seller_ask_failed_at = None
        return True

    def seller_was_not_reached(self, claim: int, now: datetime) -> bool:
        """Not so far. It is tried again, and by the reminder."""
        if claim != self.claims or self.seller_asked_at or self.seller_ask_failed_at:
            return False
        self.seller_ask_failed_at = now
        return True

    def confirm(self, kind: ConfirmedBy, by: UUID, now: datetime) -> None:
        """Also after the seller said that nothing came: money can be late."""
        self._require(CodStatus.EXPECTED, CodStatus.CLAIMED_PAID, CodStatus.DISPUTED)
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

    def open_settlement(self, now: datetime) -> bool:
        """For a parcel that ended without a delivery. False when there is nothing to settle, or
        when it was opened before."""
        if self.to_settle_since is not None or not self.may_be_with_the_seller:
            return False
        self.to_settle_since = now
        return True

    def say_repaid(self, by: UUID, now: datetime) -> None:
        """The seller's word. It settles nothing until the recipient was asked."""
        self._require_to_settle()
        if self.repaid_at is not None:
            raise Conflict("You already said that you paid this back.", code="already_said")
        self.repaid_at, self.repaid_by = now, by
        self._touch(now)

    def settle(self, how: Settlement, note: str, by: UUID, now: datetime) -> None:
        """A person who asked both sides writes down how it ended."""
        self._require_to_settle()
        if not note.strip():
            raise ValidationFailed("Say who told you, in a few words.", code="reason_required")
        self.settled_at, self.settled_by = now, by
        self.settlement, self.settlement_note = how, note.strip()
        self._touch(now)

    def chase_settlement(self, times: AnswerTimes, now: datetime) -> list[Step]:
        """As chase, once the parcel ended without a delivery."""
        steps = [Step.OPEN_SETTLEMENT] if self.open_settlement(now) else []
        if not self.is_to_settle or self.to_settle_since is None:
            return steps
        waited = now - self.to_settle_since
        if self.settlement_with_support_since is None and waited >= times.settlement_to_support:
            self.settlement_with_support_since = now
            steps.append(Step.SETTLEMENT_TO_SUPPORT)
        return steps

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
        if self.wait_ended_at is None and waited >= times.end_wait:
            self.wait_ended_at = now
            steps.append(Step.END_WAIT)
        return steps

    def snapshot(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "parcel_id": str(self.parcel_id),
            "expected": str(self.expected.amount),
            "currency": self.expected.currency,
            "reason": self.waive_reason.value if self.waive_reason else None,
            "to_settle": self.is_to_settle,
            "said_repaid": self.repaid_at is not None,
            "settlement": self.settlement.value if self.settlement else None,
        }

    def _require(self, *statuses: CodStatus) -> None:
        if self.status not in statuses:
            raise Conflict(
                _WHY_NOT[self.status],
                code="not_possible_in_this_state",
                details={"status": self.status.value},
            )

    def _require_to_settle(self) -> None:
        if self.settled_at is not None:
            raise Conflict("This was already settled.", code="already_settled")
        if self.to_settle_since is None:
            raise Conflict(
                "There is nothing to pay back while the parcel is on its way.",
                code="nothing_to_settle",
            )

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


_WHY_NOT = {
    CodStatus.EXPECTED: "Nobody has said that this was paid.",
    CodStatus.CONFIRMED: "This payment was already confirmed.",
    CodStatus.DISPUTED: "You already said that this was not received.",
    CodStatus.WAIVED: "This payment was already waived.",
}
