from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal

from app.features.parcels.domain.errors import (
    DeliveryJobNotAcceptedError,
    IllegalLegTransitionError,
    InvalidParcelDataError,
    LegOutOfOrderError,
    UnknownLegError,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import LegPlan, Licensee
from app.features.parcels.domain.values import Place, require_member
from easylocker_rules.custody import LegKind

LegFailure = Literal[
    "BREAKDOWN", "ACCIDENT", "RIDER_UNAVAILABLE", "DECLINED", "CARRIER_CLOSED", "OTHER"
]
LegClosure = Literal[
    "REDIRECTED",
    "RETURNING",
    "SKIPPED",
    "REASSIGNED",
    "CANCELLED",
    "DELIVERED",
    "IN_CUSTODY",
    "DISPOSED",
    "SEIZED",
    "LOST",
    "DAMAGED",
]
LegStatus = Literal["PLANNED", "ASSIGNED", "IN_PROGRESS", "DONE", "FAILED", "SUPERSEDED"]

OPEN_LEG_STATUSES: frozenset[LegStatus] = frozenset({"PLANNED", "ASSIGNED", "IN_PROGRESS"})


@dataclass(frozen=True)
class Carrier:
    organisation_id: str | None = None
    rider_id: str | None = None


@dataclass(frozen=True)
class ParcelLeg:
    """`seq` never changes. `stage` is the place in the route, which a replacement inherits."""

    id: str
    seq: int
    stage: int
    kind: LegKind
    from_place: Place
    to_place: Place
    price: Money
    payee_organisation_id: str | None = None
    status: LegStatus = "PLANNED"
    carrier: Carrier | None = None
    started_at: datetime | None = None
    closed_because: LegFailure | LegClosure | None = None
    failure_note: str = field(default="", repr=False)
    assigned_by: str | None = None
    licensee: Licensee | None = None

    @classmethod
    def plan(cls, plan: LegPlan, *, seq: int, stage: int) -> "ParcelLeg":
        return cls(
            id=plan.id,
            seq=seq,
            stage=stage,
            kind=plan.kind,
            from_place=plan.from_place,
            to_place=plan.to_place,
            price=plan.price,
            payee_organisation_id=plan.payee_organisation_id,
            licensee=plan.licensee,
        )

    @property
    def is_open(self) -> bool:
        return self.status in OPEN_LEG_STATUSES

    def assign(
        self,
        carrier: Carrier,
        assigned_by: str | None = None,
        licensee: Licensee | None = None,
    ) -> "ParcelLeg":
        self._require("assign", "PLANNED")
        return replace(
            self,
            status="ASSIGNED",
            carrier=carrier,
            assigned_by=assigned_by,
            licensee=licensee or self.licensee,
        )

    def start(self, at: datetime) -> "ParcelLeg":
        self._require("start", "ASSIGNED")
        return replace(self, status="IN_PROGRESS", started_at=at)

    def complete(self) -> "ParcelLeg":
        self._require("complete", "IN_PROGRESS")
        return replace(self, status="DONE")

    def fail(self, reason: LegFailure | LegClosure, note: str = "") -> "ParcelLeg":
        self._require("fail", "PLANNED", "ASSIGNED", "IN_PROGRESS")
        return replace(self, status="FAILED", closed_because=reason, failure_note=note)

    def supersede(self, reason: LegClosure) -> "ParcelLeg":
        self._require("replace", "PLANNED", "ASSIGNED")
        return replace(self, status="SUPERSEDED", closed_because=reason)

    def close(self, reason: LegClosure) -> "ParcelLeg":
        return self.fail(reason) if self.status == "IN_PROGRESS" else self.supersede(reason)

    def under_way(self, at: datetime) -> "ParcelLeg":
        """Custody can arrive before the assignment it depends on, and custody wins."""
        assigned = self.assign(Carrier()) if self.status == "PLANNED" else self
        return assigned.start(at) if assigned.status == "ASSIGNED" else assigned

    def carried_by(self, rider_id: str, at: datetime) -> "ParcelLeg":
        moving = self.under_way(at)
        return replace(moving, carrier=replace(moving.carrier or Carrier(), rider_id=rider_id))

    def _require(self, command: str, *allowed: LegStatus) -> None:
        if self.status not in allowed:
            raise IllegalLegTransitionError(self.status, command)


@dataclass(frozen=True)
class Route:
    legs: tuple[ParcelLeg, ...]

    def __post_init__(self) -> None:
        for keys in ([leg.id for leg in self.legs], [leg.seq for leg in self.legs]):
            if len(set(keys)) != len(keys):
                raise InvalidParcelDataError("two legs share an id or a sequence number")
        ordered = sorted(self.legs, key=lambda leg: (leg.stage, leg.seq))
        object.__setattr__(self, "legs", tuple(ordered))

    @classmethod
    def planned(cls, plans: Iterable[LegPlan]) -> "Route":
        return cls(
            tuple(
                ParcelLeg.plan(plan, seq=number, stage=number)
                for number, plan in enumerate(plans, start=1)
            )
        )

    @property
    def open_legs(self) -> tuple[ParcelLeg, ...]:
        return tuple(leg for leg in self.legs if leg.is_open)

    @property
    def next_to_start(self) -> ParcelLeg | None:
        """The first open leg that nobody is on yet."""
        return next((leg for leg in self.open_legs if leg.status != "IN_PROGRESS"), None)

    @property
    def final_leg_has_started(self) -> bool:
        return any(leg.kind == "FINAL" and leg.started_at is not None for leg in self.legs)

    @property
    def open_return_leg(self) -> ParcelLeg | None:
        return next((leg for leg in self.open_legs if leg.kind == "RETURN"), None)

    def leg(self, leg_id: str) -> ParcelLeg:
        for leg in self.legs:
            if leg.id == leg_id:
                return leg
        raise UnknownLegError("the parcel has no such leg")

    def assign(self, leg_id: str, carrier: Carrier, licensee: Licensee | None = None) -> "Route":
        return self._with(self.leg(leg_id).assign(carrier, licensee=licensee))

    def replace_failed(
        self, leg_id: str, reason: LegFailure, replacement_id: str, note: str = ""
    ) -> "Route":
        require_member(reason, LegFailure, "a leg failure")
        return self._replace_leg(self.leg(leg_id).fail(reason, note), replacement_id)

    def reassign(
        self,
        leg_id: str,
        carrier: Carrier,
        replacement_id: str,
        changed_by: str,
        licensee: Licensee | None = None,
    ) -> "Route":
        leg = self.leg(leg_id)
        if leg.status != "ASSIGNED":
            raise IllegalLegTransitionError(leg.status, "reassign")
        route = self._replace_leg(leg.supersede("REASSIGNED"), replacement_id)
        return route._with(route.leg(replacement_id).assign(carrier, changed_by, licensee))

    def _replace_leg(self, closed: ParcelLeg, replacement_id: str) -> "Route":
        plan = LegPlan(
            id=replacement_id,
            kind=closed.kind,
            from_place=closed.from_place,
            to_place=closed.to_place,
            price=closed.price,
            payee_organisation_id=closed.payee_organisation_id,
            licensee=closed.licensee,
        )
        return self._with(closed)._append(plan, closed.stage)

    def require_final_leg_from(self, plan: LegPlan, held_at: Place | None) -> None:
        """The new final leg starts where the open legs before it end, or where the parcel is."""
        before = [leg for leg in self.open_legs if leg.kind != "FINAL"]
        start = before[-1].to_place if before else held_at
        if start is not None and plan.from_place != start:
            raise InvalidParcelDataError("the new final leg starts somewhere else")

    def with_final_leg(self, plan: LegPlan) -> "Route":
        if plan.kind != "FINAL":
            raise InvalidParcelDataError("a new final leg must be of kind final")
        finals = [leg for leg in self.open_legs if leg.kind == "FINAL"]
        stage = finals[0].stage if finals else self._next_stage()
        closed = self._with(*(leg.close("REDIRECTED") for leg in finals))
        return closed._append(plan, stage)

    def sent_back(self, plan: LegPlan) -> "Route":
        if plan.kind != "RETURN" or plan.to_place.kind != "SELLER":
            raise InvalidParcelDataError("a return needs a return leg that ends at the seller")
        return self.abandoned("RETURNING")._append(plan, self._next_stage())

    def abandoned(self, reason: LegClosure) -> "Route":
        return self._with(*(leg.close(reason) for leg in self.open_legs))

    def start_final_leg(self, rider_id: str, at: datetime) -> "Route":
        current = next(iter(self.open_legs), None)
        if current is None:
            raise UnknownLegError("the parcel has no open final leg")
        if current.kind != "FINAL":
            raise LegOutOfOrderError("an earlier leg is still open")
        if current.carrier is None or current.carrier.rider_id != rider_id:
            raise DeliveryJobNotAcceptedError("the holding rider has not accepted this delivery")
        return self._with(current.under_way(at))

    def picked_up(self, rider_id: str, leg_id: str | None, at: datetime) -> "Route":
        named = [leg for leg in self.open_legs if leg.id == leg_id]
        leg = next(iter(named or self.open_legs), None)
        return self if leg is None else self._skip_to(leg)._with(leg.carried_by(rider_id, at))

    def reached(self, place: Place, leg_id: str | None, at: datetime) -> "Route":
        ending_here = [leg for leg in self.open_legs if leg.to_place == place]
        named = [leg for leg in ending_here if leg.id == leg_id]
        leg = next(iter(named or ending_here), None)
        return self if leg is None else self._skip_to(leg)._with(leg.under_way(at).complete())

    def _skip_to(self, target: ParcelLeg) -> "Route":
        skipped = (leg.close("SKIPPED") for leg in self.open_legs if leg.stage < target.stage)
        return self._with(*skipped)

    def _with(self, *changed: ParcelLeg) -> "Route":
        by_id = {leg.id: leg for leg in changed}
        return Route(tuple(by_id.get(leg.id, leg) for leg in self.legs))

    def _append(self, plan: LegPlan, stage: int) -> "Route":
        seq = max((leg.seq for leg in self.legs), default=0) + 1
        return Route((*self.legs, ParcelLeg.plan(plan, seq=seq, stage=stage)))

    def _next_stage(self) -> int:
        return max((leg.stage for leg in self.legs), default=0) + 1
