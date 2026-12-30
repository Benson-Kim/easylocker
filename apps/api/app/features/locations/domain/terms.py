from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import StaleVersion, ValidationFailed
from app.shared.money import Money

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


@dataclass
class PointTerms:
    """What a location is paid for each parcel, and how many it takes. Before effective_from the
    location has no terms, so it is offered nothing."""

    id: UUID
    location_id: UUID
    agreed: AgreedTerms
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def agree(cls, location_id: UUID, agreed: AgreedTerms, now: datetime) -> "PointTerms":
        return cls(uuid4(), location_id, agreed, 1, now, now)

    def in_force(self, today: date) -> bool:
        return self.agreed.effective_from <= today

    def revise(
        self, expected_version: int, agreed: AgreedTerms, today: date, now: datetime
    ) -> None:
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

    def snapshot(self) -> dict[str, Any]:
        return {
            "location_id": str(self.location_id),
            "commission": str(self.agreed.commission.amount),
            "currency": self.agreed.commission.currency,
            "max_parcels": self.agreed.max_parcels,
            "max_hold_days": self.agreed.max_hold_days,
            "effective_from": self.agreed.effective_from.isoformat(),
        }
