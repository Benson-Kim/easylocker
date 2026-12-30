from dataclasses import dataclass

from app.features.parcels.domain.facts import ReturnReason
from app.features.parcels.domain.transitions import ALLOWED_STATES
from easylocker_rules.custody import ParcelState


@dataclass(frozen=True)
class ReturnGrounds:
    """The facts that can justify a return. The person asking never states the reason. When a door
    could not be tried often enough, and never for the recipient's doing, our staff decide."""

    status: ParcelState
    already_planned: bool
    refused_at_door: bool
    failed_attempts: int
    attempt_limit: int
    destination_unavailable: bool
    uncounted_visits: int = 0
    by_our_staff: bool = False
    refusal_in_doubt: bool = False

    def reason(self) -> ReturnReason | None:
        """None when nothing justifies one yet. `Parcel.plan_return` still checks its guards."""
        if self.already_planned or self.status not in ALLOWED_STATES["plan_return"]:
            return None
        if self.status == "IN_CUSTODY":
            return "RECLAIMED_BY_SELLER"
        if self.refusal_in_doubt:
            return None
        if self.status == "EXPIRED":
            return "REFUSED_BY_RECIPIENT" if self.refused_at_door else "UNCLAIMED"
        if self.status == "RETURNING":
            return None
        if self.refused_at_door:
            return "REFUSED_BY_RECIPIENT"
        if self.failed_attempts >= self.attempt_limit:
            return "ATTEMPTS_EXHAUSTED"
        if self.by_our_staff and self.uncounted_visits >= self.attempt_limit:
            return "NOT_DELIVERABLE"
        return "DESTINATION_UNAVAILABLE" if self.destination_unavailable else None
