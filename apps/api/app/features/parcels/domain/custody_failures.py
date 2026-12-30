"""What the custody applier does when the aggregate raises. It always rolls back first."""

from dataclasses import dataclass
from typing import Literal

from app.features.parcels.domain.errors import (
    ParcelError,
    RefusedError,
    StaleDecisionError,
)


@dataclass(frozen=True)
class StoreConflict:
    """A person must decide. `refusal` names the rule that said no, for support."""

    refusal: str
    reason: Literal["WRONG_STATE"] = "WRONG_STATE"


@dataclass(frozen=True)
class JudgeAgain:
    """The parcel moved on after the event was judged. Nothing is wrong with the event."""


@dataclass(frozen=True)
class RetryAndAlert:
    """Our own code or data is at fault, so the event stays unapplied and nobody is blamed."""


AfterFailure = StoreConflict | JudgeAgain | RetryAndAlert


def after_failure(error: ParcelError) -> AfterFailure:
    """Only a business refusal becomes a conflict. Anything else would hide a fault of ours in the
    queue of a person who cannot fix it."""
    if isinstance(error, RefusedError):
        return StoreConflict(type(error).__name__.removesuffix("Error"))
    if isinstance(error, StaleDecisionError):
        return JudgeAgain()
    return RetryAndAlert()
