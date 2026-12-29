"""What happened to a parcel, as its recipient reads it."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, get_args

from easylocker_rules.custody import TERMINAL_STATES, ParcelState

StepKind = Literal[
    "BOOKED",
    "COLLECTED",
    "AT_HUB",
    "LEFT_FOR",
    "AT_POINT",
    "WITH_RIDER",
    "TRIED",
    "REFUSED",
    "REFUSAL_DENIED",
    "REFUSAL_TRUE",
    "WANTED_AFTER_ALL",
    "HANDED_OVER",
    "REPORTED",
    "TIME_ENDED",
    "LEFT_FOR_SELLER",
    "BACK_WITH_SELLER",
    "IN_CUSTODY",
    "CANCELLED",
    "LOST",
    "DAMAGED",
    "DISPOSED",
]
MissedReason = Literal[
    "NOT_ANSWERING",
    "NOT_FOUND",
    "UNSAFE",
    "CLOSED",
    "PAYMENT_NOT_ANSWERED",
    "LEFT_EARLY",
]

_STEPS: dict[str, StepKind] = {
    "ParcelBooked": "BOOKED",
    "ParcelCollected": "COLLECTED",
    "ParcelAtHub": "AT_HUB",
    "ParcelInTransit": "LEFT_FOR",
    "ParcelAtPoint": "AT_POINT",
    "ParcelInLocker": "AT_POINT",
    "ParcelOutForDelivery": "WITH_RIDER",
    "DeliveryAttemptFailed": "TRIED",
    "RecipientRefusedParcel": "REFUSED",
    "RedeliveryAccepted": "WANTED_AFTER_ALL",
    "ParcelDelivered": "HANDED_OVER",
    "ParcelDisputed": "REPORTED",
    "ParcelExpired": "TIME_ENDED",
    "ParcelReturning": "LEFT_FOR_SELLER",
    "ParcelReturned": "BACK_WITH_SELLER",
    "ParcelInCustody": "IN_CUSTODY",
    "ParcelCancelled": "CANCELLED",
    "ParcelRefusedBeforeDispatch": "CANCELLED",
    "ParcelLost": "LOST",
    "ParcelDamaged": "DAMAGED",
    "ParcelDisposed": "DISPOSED",
}
"""Whatever is not here concerns only those who carry the parcel."""


_FINDINGS: dict[str | None, StepKind] = {"DENIED": "REFUSAL_DENIED", "TRUE": "REFUSAL_TRUE"}
"""What came of a refusal. That we could not reach them is for support."""


@dataclass(frozen=True)
class Spot:
    name: str
    area: str


@dataclass(frozen=True)
class Happening:
    type: str
    at: datetime
    from_status: str | None
    spot: Spot | None
    reason: str | None
    is_confirmed: bool


@dataclass(frozen=True)
class Step:
    kind: StepKind
    at: datetime
    spot: Spot | None
    is_confirmed: bool


@dataclass(frozen=True)
class Missed:
    at: datetime
    reason: MissedReason


ENDS_A_VISIT = (
    "ParcelOutForDelivery",
    "ParcelRedirected",
    "RecipientRefusedParcel",
    "RedeliveryAccepted",
)


def steps_of(news: Sequence[Happening]) -> list[Step]:
    """Newest first, as they came. Only a parcel that leaves a hub has left for somewhere."""
    return [
        Step(kind, item.at, item.spot, item.is_confirmed)
        for item in news
        if (kind := _kind_of(item)) is not None
    ]


def _kind_of(item: Happening) -> StepKind | None:
    if item.type == "RefusalAnswered":
        return _FINDINGS.get(item.reason)
    if item.type == "ParcelInTransit" and item.from_status != "AT_HUB":
        return None
    return _STEPS.get(item.type)


def missed_visit(status: ParcelState, news: Sequence[Happening]) -> Missed | None:
    """The last visit, when it brought nothing and nothing has followed it yet."""
    if status not in ("IN_TRANSIT", "AT_HUB"):
        return None
    for item in news:
        if item.type in ENDS_A_VISIT:
            return None
        if item.type == "DeliveryAttemptFailed" and item.reason in get_args(MissedReason):
            return Missed(item.at, item.reason)  # type: ignore[arg-type]
    return None


@dataclass(frozen=True)
class Refusal:
    """`by_themselves` when they said it on their own page or phone, not somebody for them."""

    at: datetime
    by_themselves: bool


def refusal_of(
    status: ParcelState,
    reason: str | None,
    news: Sequence[Happening],
    said_at: datetime | None,
) -> Refusal | None:
    """`reason` is empty once they took it after all. What state the parcel is in says nothing about
    a refusal."""
    if reason is None or status in TERMINAL_STATES:
        return None
    at = next((item.at for item in news if item.type == "RecipientRefusedParcel"), None)
    return Refusal(at, said_at is not None and said_at >= at) if at else None


def refused_early_at(news: Sequence[Happening]) -> datetime | None:
    """When its recipient refused it, before it left the seller."""
    early = (item.at for item in news if item.type == "ParcelRefusedBeforeDispatch")
    return next(early, None)
