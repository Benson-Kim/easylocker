"""What a seller may do before we know them well, and when we do."""

from dataclasses import dataclass
from datetime import datetime, timedelta

RAISE_AFTER = timedelta(days=30)
RAISE_AFTER_DELIVERED = 30


@dataclass(frozen=True)
class SellerRecord:
    """in_good_standing_since is when the seller was approved, or last reinstated. None when it
    is not active, or was never approved."""

    in_good_standing_since: datetime | None
    delivered_parcels: int

    def may_have_limits_raised(self, now: datetime) -> bool:
        since = self.in_good_standing_since
        return (
            since is not None
            and now - since >= RAISE_AFTER
            and self.delivered_parcels >= RAISE_AFTER_DELIVERED
        )
