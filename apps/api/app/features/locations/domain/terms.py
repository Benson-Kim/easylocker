from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed
from app.shared.money import Money, has_cents

MOST_PARCELS = 100_000
MOST_HOLD_DAYS = 90


@dataclass(frozen=True)
class AgreedTerms:
    commission: Money
    max_parcels: int
    max_hold_days: int
    effective_from: date

    def __post_init__(self) -> None:
        if not 1 <= self.max_parcels <= MOST_PARCELS:
            raise ValidationFailed("The parcel limit is out of range.", code="invalid_terms")
        if not 1 <= self.max_hold_days <= MOST_HOLD_DAYS:
            raise ValidationFailed("The hold limit is out of range.", code="invalid_terms")

    def is_no_worse_than(self, other: "AgreedTerms") -> bool:
        """For the shop: at least as much money, no parcel for longer, and room for as many."""
        return (
            self.commission.currency == other.commission.currency
            and self.commission.amount >= other.commission.amount
            and self.max_hold_days <= other.max_hold_days
            and self.max_parcels == other.max_parcels
        )


def _require_payable(agreed: AgreedTerms) -> None:
    """It is part of what a seller pays."""
    if has_cents(agreed.commission):
        raise ValidationFailed(
            "The commission is in whole shillings. M-Pesa takes no cents.", code="price_not_whole"
        )


@dataclass(frozen=True)
class TermsNotice:
    today: date
    days: int


@dataclass(frozen=True)
class NextTerms:
    """What a second person agrees to exactly as it stands. The shop hears of it then."""

    agreed: AgreedTerms
    proposed_by: UUID
    approved_by: UUID | None = None


@dataclass
class PointTerms:
    """What a location is paid for each parcel, and how many it takes. Before effective_from the
    location has no terms, so it is offered nothing. A location in service is changed only through
    next, which starts on its day."""

    id: UUID
    location_id: UUID
    agreed: AgreedTerms
    version: int
    created_at: datetime
    updated_at: datetime
    next: NextTerms | None = None

    @classmethod
    def agree(cls, location_id: UUID, agreed: AgreedTerms, now: datetime) -> "PointTerms":
        _require_payable(agreed)
        return cls(uuid4(), location_id, agreed, 1, now, now)

    def in_force(self, today: date) -> bool:
        return self.agreed.effective_from <= today

    def revise(
        self, expected_version: int, agreed: AgreedTerms, today: date, now: datetime
    ) -> None:
        _require_payable(agreed)
        if self.version != expected_version:
            raise StaleVersion
        if self.in_force(today) and agreed.effective_from > today:
            raise ValidationFailed(
                "New terms replace the old ones at once, so they cannot start later.",
                code="terms_start_later",
            )
        self.agreed = agreed
        self.version += 1
        self.updated_at = now

    def propose(
        self,
        expected_version: int,
        agreed: AgreedTerms,
        person: UUID,
        notice: TermsNotice,
        now: datetime,
    ) -> None:
        """Replaces whatever was proposed before, also when it was approved."""
        _require_payable(agreed)
        if self.version != expected_version:
            raise StaleVersion
        self._require_notice(agreed, notice)
        self.next = NextTerms(agreed, person)
        self._changed(now)

    def approve(
        self, expected_version: int, person: UUID, notice: TermsNotice, now: datetime
    ) -> None:
        """The notice counts from here, because the shop hears of it only now."""
        if self.version != expected_version:
            raise StaleVersion
        wanted = self._proposed()
        if wanted.approved_by is not None:
            raise Conflict("These terms are approved already.", code="terms_approved")
        if wanted.proposed_by == person:
            raise Forbidden("Someone else has to approve this.", code="second_person_needed")
        self._require_notice(wanted.agreed, notice)
        self.next = replace(wanted, approved_by=person)
        self._changed(now)

    def withdraw(self, expected_version: int, now: datetime) -> None:
        if self.version != expected_version:
            raise StaleVersion
        self._proposed()
        self.next = None
        self._changed(now)

    def start_next(self, today: date, now: datetime) -> bool:
        wanted = self.next
        if wanted is None or wanted.approved_by is None or wanted.agreed.effective_from > today:
            return False
        self.agreed, self.next = wanted.agreed, None
        self._changed(now)
        return True

    def _proposed(self) -> NextTerms:
        if self.next is None:
            raise Conflict("No new terms are proposed.", code="nothing_proposed")
        return self.next

    def _require_notice(self, agreed: AgreedTerms, notice: TermsNotice) -> None:
        better = agreed.is_no_worse_than(self.agreed)
        earliest = notice.today if better else notice.today + timedelta(days=notice.days)
        if agreed.effective_from < earliest:
            raise ValidationFailed(
                f"These terms can start on {earliest.isoformat()} at the earliest.",
                code="terms_notice_too_short",
            )

    def _changed(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {
            "location_id": str(self.location_id),
            "commission": str(self.agreed.commission.amount),
            "currency": self.agreed.commission.currency,
            "max_parcels": self.agreed.max_parcels,
            "max_hold_days": self.agreed.max_hold_days,
            "effective_from": self.agreed.effective_from.isoformat(),
            "next": _summary(self.next) if self.next else None,
        }


def _summary(wanted: NextTerms) -> dict[str, Any]:
    agreed = wanted.agreed
    return {
        "commission": str(agreed.commission.amount),
        "max_parcels": agreed.max_parcels,
        "max_hold_days": agreed.max_hold_days,
        "effective_from": agreed.effective_from.isoformat(),
        "approved": wanted.approved_by is not None,
    }
