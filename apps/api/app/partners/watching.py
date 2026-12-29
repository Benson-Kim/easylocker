"""Which parcels wait for somebody, and for how long that may last."""

from collections.abc import Iterator, Sequence
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.queries import locked_since
from app.features.custody.ports import ToCall
from app.features.custody.queries import searches_open
from app.features.devices.queries import last_heard_of
from app.features.identity.queries import organisation_card, person_card, rides_for
from app.features.identity.wiring import named_person_of
from app.features.messages.queries import has_not_heard_of_the_code, reached_nobody
from app.features.parcels.queries import (
    carries_for,
    changed_at,
    is_for_its_recipient,
    is_going_on,
    last_move_of,
    on_hold_among,
    refusal_in_doubt,
    riders_overdue,
    standing_still,
)
from app.features.settings.queries import (
    GRANTS_LOCKED_HOLDS_HOURS,
    RIDERS_CALL_AFTER_MINUTES,
    RIDERS_EMERGENCY_NUMBER,
    RIDERS_EXPECTED_HAND_OFF_HOURS,
    WATCH_AT_HUB_HOURS,
    WATCH_DISPUTED_HOURS,
    WATCH_EXPIRED_HOURS,
    WATCH_IN_CUSTODY_HOURS,
    WATCH_LATE_HOURS,
    WATCH_RETURNING_HOURS,
    SqlSettingValues,
)
from app.shared.uow import UnitOfWork

WATCHED = {
    "AT_HUB": WATCH_AT_HUB_HOURS,
    "EXPIRED": WATCH_EXPIRED_HOURS,
    "RETURNING": WATCH_RETURNING_HOURS,
    "DISPUTED": WATCH_DISPUTED_HOURS,
    "IN_CUSTODY": WATCH_IN_CUSTODY_HOURS,
}
"""Before the collection the seller has the parcel, and one that waits for its recipient has a last
day of its own."""


WITH_A_RIDER = ("IN_TRANSIT", "OUT_FOR_DELIVERY")


class LockedCodes:
    """The recipient cannot collect it: their code is locked, or the shop cannot find it."""

    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def holds_time_still(self, parcel_id: UUID) -> bool:
        """While no code opens the parcel, or its recipient has not heard of the one that does, and
        while its shop cannot find it."""
        if searches_open(self._session, [parcel_id]):
            return True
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
        late = timedelta(
            hours=values.value(RIDERS_EXPECTED_HAND_OFF_HOURS, now)
            + values.value(WATCH_LATE_HOURS, now)
        )
        self._limits |= dict.fromkeys(WITH_A_RIDER, late)

    def standing_still(self) -> Iterator[tuple[UUID, str]]:
        """Not those on hold. Somebody has to look at the hold again, which is a task of its own."""
        for parcel_id, status in standing_still(self._session, self._limits, self._now):
            if not on_hold_among(self._session, [parcel_id]):
                yield parcel_id, status

    def longest_in(self, status: str) -> timedelta:
        return self._limits[status]

    def moved_since(self, parcel_id: UUID, moment: datetime) -> bool:
        changed = changed_at(self._session, parcel_id)
        return changed is not None and changed > moment

    def refusal_in_doubt(self, parcel_id: UUID) -> bool:
        return refusal_in_doubt(self._session, parcel_id)

    def has_no_code(self, parcel_id: UUID) -> bool:
        is_locked = locked_since(self._session, parcel_id) is not None
        return is_locked and is_for_its_recipient(self._session, parcel_id)

    def reached_nobody(self, parcel_id: UUID) -> bool:
        return is_going_on(self._session, parcel_id) and reached_nobody(self._session, parcel_id)


class WatchedRiders:
    """A rider is expected to hand on what they took last within some hours. That stands in for
    the end of a planned route until there are any."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._session = uow.session
        self._now = now = uow.context.now()
        self._values = values = SqlSettingValues(uow.session)
        self._expected = timedelta(hours=values.value(RIDERS_EXPECTED_HAND_OFF_HOURS, now))
        self._patience = timedelta(minutes=values.value(RIDERS_CALL_AFTER_MINUTES, now))

    def silent(self) -> Iterator[UUID]:
        overdue = riders_overdue(self._session, self._now - self._expected - self._patience)
        for person_id, moved_at in sorted(overdue.items()):
            if not self._heard_since(person_id, moved_at + self._expected):
                yield person_id

    def is_silent(self, person_id: UUID) -> bool:
        moved_at = last_move_of(self._session, person_id)
        if moved_at is None or self._now < moved_at + self._expected + self._patience:
            return False
        return not self._heard_since(person_id, moved_at + self._expected)

    def heard_of(self, person_id: UUID) -> datetime:
        signs = (last_heard_of(self._session, person_id), last_move_of(self._session, person_id))
        return max((sign for sign in signs if sign is not None), default=self._now)

    def has_parcels(self, person_id: UUID, organisation_id: UUID | None = None) -> bool:
        if organisation_id is not None:
            return carries_for(self._session, person_id, organisation_id)
        return last_move_of(self._session, person_id) is not None

    def to_call(self, person_id: UUID) -> Sequence[ToCall]:
        rider = person_card(self._session, person_id)
        named = named_person_of(self._uow, person_id)
        employers = rides_for(self._session, person_id)
        carrier = organisation_card(self._session, employers[0]) if employers else None
        number = str(self._values.value(RIDERS_EMERGENCY_NUMBER, self._now))
        return (
            ToCall("RIDER", rider.name if rider else None, rider.phone if rider else None),
            ToCall("NAMED_PERSON", named.name if named else None, named.phone if named else None),
            ToCall(
                "CARRIER", carrier.name if carrier else None, carrier.phone if carrier else None
            ),
            ToCall("EMERGENCY", None, number),
        )

    def _heard_since(self, person_id: UUID, moment: datetime) -> bool:
        heard = last_heard_of(self._session, person_id)
        return heard is not None and heard >= moment
