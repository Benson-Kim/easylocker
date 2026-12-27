from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Protocol
from uuid import UUID

from app.features.pay_on_delivery.domain.record import (
    AnswerTimes,
    Channel,
    CodRecord,
    CodStatus,
)
from app.features.pay_on_delivery.domain.till import SellerTill
from app.shared.money import Money
from app.shared.scope import Scope
from app.shared.secret import Secret


@dataclass(frozen=True)
class UnrecordedPayment:
    """A parcel that the previous release booked while this one was rolled out."""

    parcel_id: UUID
    seller_id: UUID
    expected: Money


class CodRecords(Protocol):
    """Whoever locks a record holds its parcel's lock already. So what the hand-over read under
    that lock stays true until it is done."""

    def is_owned(self, scope: Scope, parcel_id: UUID) -> bool:
        """Takes no lock."""

    def lock(self, scope: Scope, parcel_id: UUID) -> CodRecord | None: ...

    def due(self, times: AnswerTimes, now: datetime, limit: int) -> Sequence[UUID]:
        """Parcels with a claim whose next step is due. Those that ended are left out."""

    def to_open(self, limit: int) -> Sequence[UUID]:
        """Parcels that ended without a delivery, whose money may be with the seller and is in
        nobody's list yet."""

    def settlements_due(self, times: AnswerTimes, now: datetime, limit: int) -> Sequence[UUID]:
        """Settlements that support has to take over now."""

    def missing(self, booked_since: datetime, limit: int) -> Sequence[UnrecordedPayment]:
        """Locks nothing."""

    def add(self, record: CodRecord) -> None: ...

    def save(self, record: CodRecord, expected_version: int) -> None: ...

    def save_steps(self, record: CodRecord) -> None:
        """Only what chase and chase_settlement wrote down. The version stays."""


class Tills(Protocol):
    def of(self, seller_id: UUID) -> SellerTill | None:
        """Locks it."""

    def add(self, till: SellerTill) -> None:
        """Raises StaleVersion when the seller already has one."""

    def save(self, till: SellerTill, expected_version: int) -> None: ...


class PaidParcel(Protocol):
    """A parcel held under its lock. Each command saves and records itself."""

    @property
    def has_ended(self) -> bool: ...

    @property
    def ended_without_delivery(self) -> bool: ...

    def pause_deadline(self) -> bool:
        """False when the parcel is not waiting to be collected, or its time stands still."""

    def resume_deadline(self) -> None:
        """Harmless when it was not paused."""

    def leave_time_to_collect(self, at_least: timedelta) -> None:
        """From now. Harmless when more is left, or when nobody has to collect it."""


class PaidParcels(Protocol):
    def lock(self, parcel_id: UUID) -> PaidParcel | None: ...


@dataclass(frozen=True)
class ClaimRules:
    max_claims: int
    collect_after_answer: timedelta


class TimesInForce(Protocol):
    def at(self, moment: datetime) -> AnswerTimes: ...


class ClaimRulesInForce(Protocol):
    def rules_at(self, moment: datetime) -> ClaimRules: ...


class SellerAdministrators(Protocol):
    def signed_in_recently(self, token: Secret) -> bool:
        """Whether this sign-in is only minutes old."""

    def tell_till_changed(self, seller_id: UUID) -> None:
        """Each of them, on their own phone, through the outbox."""


class PeopleWhoAnswer(Protocol):
    """Of a seller, as they are now."""

    def of(self, seller_id: UUID) -> Sequence[UUID]: ...

    def phone_of(self, seller_id: UUID, person_id: UUID) -> Secret | None:
        """None when they cannot answer any more, or have no phone."""


LATE = timedelta(minutes=5)
"""Two clocks never agree. A claim is called late from here on."""
KENYA = timezone(timedelta(hours=3))


@dataclass(frozen=True)
class SellerQuestion:
    """For one person who can answer, on their own phone."""

    parcel_id: UUID
    tracking_number: str
    expected: Money = field(repr=False)
    till_ends_in: str | None = field(repr=False)
    phone: Secret = field(repr=False)
    made_at: datetime
    heard_at: datetime

    @property
    def text(self) -> str:
        till = f" to your till ending {self.till_ends_in}" if self.till_ends_in else ""
        said = f"The buyer of parcel {self.tracking_number} says they paid"
        amount = f"{self.expected.currency} {self.expected.amount}"
        late = ""
        if self.heard_at - self.made_at > LATE:
            late = (
                f" They said so on {_in_kenya(self.made_at)}, and we heard it only at"
                f" {_in_kenya(self.heard_at)}, because the phone there was offline."
            )
        return (
            f"{said} {amount}{till}.{late} Look in your own M-Pesa first, not at a message they"
            " show. Then answer in EasyLocker: it came, or it did not."
        )


def _in_kenya(moment: datetime) -> str:
    return f"{moment.astimezone(KENYA):%d %b %H:%M}"


@dataclass(frozen=True)
class SellerReminder:
    seller_id: UUID
    parcel_id: UUID
    tracking_number: str
    expected: Money


@dataclass(frozen=True)
class RecipientUpdate:
    """`status` is what the seller answered, or CLAIMED_PAID while there is no answer.
    `wait_is_over` says that the seller was never reached and the time to collect goes on."""

    parcel_id: UUID
    tracking_number: str
    recipient_phone: Secret = field(repr=False)
    status: CodStatus
    wait_is_over: bool = False


@dataclass(frozen=True)
class MoneyToSettle:
    """The parcel ended without a delivery, and somebody said that it was paid. `status` says
    whether the seller had it, denies it or never answered, so that no message claims more."""

    parcel_id: UUID
    seller_id: UUID
    tracking_number: str
    expected: Money
    recipient_phone: Secret = field(repr=False)
    status: CodStatus
    said_repaid: bool


class PaymentNotices(Protocol):
    def ask_seller(
        self, notice: SellerQuestion, *, message_id: UUID, timeout: timedelta
    ) -> Channel | None:
        """The channel of the provider that took it. None when no provider did. Raises when it
        could not be handed over."""

    def remind_seller(
        self, notice: SellerReminder, *, message_id: UUID, timeout: timedelta
    ) -> Channel | None:
        """The same."""

    def update_recipient(
        self, notice: RecipientUpdate, *, message_id: UUID, timeout: timedelta
    ) -> None: ...

    def tell_seller_to_settle(
        self, notice: MoneyToSettle, *, message_id: UUID, timeout: timedelta
    ) -> None: ...

    def tell_recipient_of_settlement(
        self, notice: MoneyToSettle, *, message_id: UUID, timeout: timedelta
    ) -> None: ...
