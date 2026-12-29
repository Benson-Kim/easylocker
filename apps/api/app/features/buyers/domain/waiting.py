"""How long a parcel waits for its recipient, and what is known of the place where it does."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from math import ceil

NEWS_IS_OLD_AFTER = timedelta(hours=4)
"""Of opening time without a sign of any phone at the place. A shop that is closed is not silent."""
DAYS_SHOWN = 14
A_DAY = timedelta(days=1)


@dataclass(frozen=True)
class PlaceDay:
    on: date
    hours: Sequence[tuple[time, time]]
    is_unusual: bool


@dataclass(frozen=True)
class Place:
    """`gives_out` is false while no parcel can be collected there. `out_since` is set as long as
    nobody loses time by it."""

    name: str
    area: str
    landmark: str | None
    days: Sequence[PlaceDay]
    gives_out: bool
    out_since: datetime | None
    last_heard_at: datetime | None
    is_silent: bool


@dataclass(frozen=True)
class Wait:
    """`until` is empty while the time stands still, because nobody knows the day yet. `days_left`
    is then what is left of it, in days that have begun."""

    until: datetime | None
    days_left: int | None


def wait_of(deadline: datetime | None, *stopped: datetime | None) -> Wait | None:
    if deadline is None:
        return None
    since = min((moment for moment in stopped if moment is not None), default=None)
    if since is None:
        return Wait(deadline, None)
    return Wait(None, max(ceil((deadline - since) / A_DAY), 0))


def said_since(moment: datetime | None, corrected_at: datetime | None) -> bool:
    """What an earlier number said does not count for the one the parcel has now."""
    return moment is not None and (corrected_at is None or moment >= corrected_at)
