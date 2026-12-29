"""Which codes a parcel needs in the state it is in."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.features.access_grants.domain.grant import DeliveryMode, GrantPurpose, GrantScope
from app.features.access_grants.domain.holder import CodeHolder, HolderKind
from easylocker_rules import Holder, phone_suffix
from easylocker_rules.custody import TERMINAL_STATES, LegKind, ParcelState

FOLLOWS_THE_PARCEL = frozenset(
    {GrantPurpose.COLLECT, GrantPurpose.DEPOSIT, GrantPurpose.HANDOVER, GrantPurpose.RETURN}
)
"""Issued and revoked as the parcel moves. The others are asked for one at a time."""

_ON_THE_WAY: frozenset[ParcelState] = frozenset({"IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY"})
_WAITING: frozenset[ParcelState] = frozenset({"AT_POINT", "IN_LOCKER", "EXPIRED"})


@dataclass(frozen=True)
class OpenLeg:
    id: UUID
    kind: LegKind
    rider_id: UUID | None


@dataclass(frozen=True)
class ParcelFacts:
    """`open_legs` are those not finished yet, in route order. `point_id` is the point it goes to,
    and None for a door and a locker.
    While the recipient's number is changing nobody has a code. `number_changed_at` is when two
    people last gave it another one."""

    id: UUID
    seller_id: UUID
    status: ParcelState
    held_by: Holder
    goes_to_locker: bool
    point_id: UUID | None
    pays_on_delivery: bool
    open_legs: tuple[OpenLeg, ...]
    phone: str = field(repr=False)
    declared_value: Decimal | None = None
    number_is_changing: bool = False
    number_changed_at: datetime | None = None

    @property
    def goes_to_door(self) -> bool:
        return self.point_id is None and not self.goes_to_locker

    @property
    def has_ended(self) -> bool:
        return self.status in TERMINAL_STATES

    def has_open_leg(self, leg_id: UUID | None) -> bool:
        return leg_id is None or any(leg.id == leg_id for leg in self.open_legs)


@dataclass(frozen=True)
class Need:
    """tell_now is false while the code waits for the parcel. The place it goes to is sent what it
    checks codes with ahead of time, and the recipient hears once there is something to collect."""

    scope: GrantScope
    holder: CodeHolder
    phone: str | None = field(default=None, repr=False)
    tell_now: bool = True
    phone_since: datetime | None = None

    @property
    def phone_suffix(self) -> str | None:
        return None if self.phone is None else phone_suffix(self.phone)


def needs_of(parcel: ParcelFacts) -> tuple[Need, ...]:
    return tuple(_needs(parcel))


def _needs(parcel: ParcelFacts) -> Iterator[Need]:
    seller = CodeHolder(HolderKind.SELLER, parcel.seller_id)
    next_leg = parcel.open_legs[0] if parcel.open_legs else None
    going_back = next((leg for leg in parcel.open_legs if leg.kind == "RETURN"), None)
    if parcel.status == "READY" and next_leg:
        yield Need(_scope(parcel, GrantPurpose.COLLECT, next_leg.id), seller)
    elif going_back:
        if parcel.status in _ON_THE_WAY | _WAITING | {"RETURNING"}:
            yield Need(_scope(parcel, GrantPurpose.RETURN, going_back.id), seller)
    elif parcel.number_is_changing:
        return
    elif parcel.status in _WAITING:
        yield _handover(parcel)
    elif parcel.status in _ON_THE_WAY and next_leg and next_leg.kind == "FINAL":
        yield _handover(parcel)
        if parcel.goes_to_locker and next_leg.rider_id:
            yield Need(
                _scope(parcel, GrantPurpose.DEPOSIT, next_leg.id, next_leg.rider_id),
                CodeHolder(HolderKind.RIDER, next_leg.rider_id),
            )


def _handover(parcel: ParcelFacts) -> Need:
    """Without a leg: the same code opens at the door, at the counter and at the locker."""
    return Need(
        _scope(parcel, GrantPurpose.HANDOVER, None),
        CodeHolder(HolderKind.RECIPIENT, parcel.id),
        parcel.phone,
        tell_now=parcel.goes_to_door or parcel.status in _WAITING,
        phone_since=parcel.number_changed_at,
    )


def _scope(
    parcel: ParcelFacts, purpose: GrantPurpose, leg_id: UUID | None, rider_id: UUID | None = None
) -> GrantScope:
    return GrantScope(parcel.id, purpose, DeliveryMode.OFFLINE, leg_id, rider_id)


def is_told_now(parcel: ParcelFacts, scope: GrantScope) -> bool:
    return all(need.tell_now for need in needs_of(parcel) if need.scope == scope)
