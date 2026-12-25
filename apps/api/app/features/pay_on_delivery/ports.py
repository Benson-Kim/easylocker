from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.pay_on_delivery.domain.record import AnswerTimes, CodRecord, CodStatus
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

    def missing(self, booked_since: datetime, limit: int) -> Sequence[UnrecordedPayment]:
        """Locks nothing."""

    def add(self, record: CodRecord) -> None: ...

    def save(self, record: CodRecord, expected_version: int) -> None: ...

    def save_steps(self, record: CodRecord) -> None:
        """Only what chase wrote down. The version stays."""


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

    def pause_deadline(self) -> bool:
        """False when the parcel is not waiting to be collected, or its time stands still."""

    def resume_deadline(self) -> None:
        """Harmless when it was not paused."""


class PaidParcels(Protocol):
    def lock(self, parcel_id: UUID) -> PaidParcel | None: ...


class TimesInForce(Protocol):
    def at(self, moment: datetime) -> AnswerTimes: ...


class SellerAdministrators(Protocol):
    def signed_in_recently(self, token: Secret) -> bool:
        """Whether this sign-in is only minutes old."""

    def tell_till_changed(self, seller_id: UUID) -> None:
        """Each of them, on their own phone, through the outbox."""


@dataclass(frozen=True)
class SellerReminder:
    seller_id: UUID
    parcel_id: UUID
    tracking_number: str
    expected: Money


@dataclass(frozen=True)
class RecipientUpdate:
    """`status` is what the seller answered, or CLAIMED_PAID while there is no answer."""

    parcel_id: UUID
    tracking_number: str
    recipient_phone: Secret = field(repr=False)
    status: CodStatus


class PaymentNotices(Protocol):
    def remind_seller(
        self, notice: SellerReminder, *, message_id: UUID, timeout: timedelta
    ) -> None: ...

    def update_recipient(
        self, notice: RecipientUpdate, *, message_id: UUID, timeout: timedelta
    ) -> None: ...
