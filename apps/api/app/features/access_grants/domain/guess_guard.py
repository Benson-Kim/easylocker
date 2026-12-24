from dataclasses import dataclass
from enum import Enum


class GuessScope(str, Enum):
    PARCEL = "parcel"
    LOCATION = "location"
    SOURCE = "source"


@dataclass(frozen=True)
class RecentFailures:
    """Wrong codes inside the window, over every grant, new or replaced."""

    parcel: int
    location: int
    source: int


@dataclass(frozen=True)
class GuessLimits:
    parcel: int
    location: int
    source: int


@dataclass(frozen=True)
class GuessDecision:
    """Any exceeded limit refuses the attempt before the code is looked at, and alerts a person."""

    exceeded: tuple[GuessScope, ...] = ()

    @property
    def allowed(self) -> bool:
        return not self.exceeded


def decide_attempt(failures: RecentFailures, limits: GuessLimits) -> GuessDecision:
    counted = (
        (GuessScope.PARCEL, failures.parcel, limits.parcel),
        (GuessScope.LOCATION, failures.location, limits.location),
        (GuessScope.SOURCE, failures.source, limits.source),
    )
    return GuessDecision(tuple(scope for scope, seen, limit in counted if seen >= limit))
