"""Which parcels wait for somebody, and for how long that may last."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.queries import locked_since
from app.features.messages.queries import has_not_heard_of_the_code, reached_nobody
from app.features.parcels.queries import (
    changed_at,
    is_for_its_recipient,
    is_going_on,
    standing_still,
)
from app.features.settings.queries import (
    GRANTS_LOCKED_HOLDS_HOURS,
    WATCH_AT_HUB_HOURS,
    WATCH_DISPUTED_HOURS,
    WATCH_EXPIRED_HOURS,
    WATCH_IN_CUSTODY_HOURS,
    WATCH_ON_THE_WAY_HOURS,
    WATCH_RETURNING_HOURS,
    SqlSettingValues,
)

WATCHED = {
    "IN_TRANSIT": WATCH_ON_THE_WAY_HOURS,
    "OUT_FOR_DELIVERY": WATCH_ON_THE_WAY_HOURS,
    "AT_HUB": WATCH_AT_HUB_HOURS,
    "EXPIRED": WATCH_EXPIRED_HOURS,
    "RETURNING": WATCH_RETURNING_HOURS,
    "DISPUTED": WATCH_DISPUTED_HOURS,
    "IN_CUSTODY": WATCH_IN_CUSTODY_HOURS,
}
"""Before the collection the seller has the parcel, and one that waits for its recipient has a last
day of its own."""


class LockedCodes:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def holds_time_still(self, parcel_id: UUID) -> bool:
        """While no code opens the parcel, or its recipient has not heard of the one that does."""
        locked = locked_since(self._session, parcel_id)
        since = locked or has_not_heard_of_the_code(self._session, parcel_id)
        if since is None:
            return False
        hours = SqlSettingValues(self._session).value(GRANTS_LOCKED_HOLDS_HOURS, self._now)
        return self._now < since + timedelta(hours=hours)


class WatchedParcels:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now
        values = SqlSettingValues(session)
        self._limits = {
            status: timedelta(hours=values.value(key, now)) for status, key in WATCHED.items()
        }

    def standing_still(self) -> Iterator[tuple[UUID, str]]:
        return standing_still(self._session, self._limits, self._now)

    def longest_in(self, status: str) -> timedelta:
        return self._limits[status]

    def moved_since(self, parcel_id: UUID, moment: datetime) -> bool:
        changed = changed_at(self._session, parcel_id)
        return changed is not None and changed > moment

    def has_no_code(self, parcel_id: UUID) -> bool:
        is_locked = locked_since(self._session, parcel_id) is not None
        return is_locked and is_for_its_recipient(self._session, parcel_id)

    def reached_nobody(self, parcel_id: UUID) -> bool:
        return is_going_on(self._session, parcel_id) and reached_nobody(self._session, parcel_id)
