from typing import Literal

from easylocker_rules.custody import TERMINAL_STATES, ParcelState

Progress = Literal["moving", "waiting", "ended"]
WAITING: frozenset[ParcelState] = frozenset({"AT_POINT", "IN_LOCKER"})


def progress_of(status: ParcelState) -> Progress:
    """All that somebody learns who has not shown whose parcel it is."""
    if status in TERMINAL_STATES:
        return "ended"
    return "waiting" if status in WAITING else "moving"
