from dataclasses import dataclass
from datetime import datetime
from functools import reduce
from itertools import pairwise
from operator import add
from typing import Literal

from app.features.parcels.domain.errors import (
    InvalidParcelDataError,
    ParcelDoesNotFitError,
    QuoteExpiredError,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.values import (
    Destination,
    Place,
    require_aware,
    require_member,
    require_text,
)
from easylocker_rules import ParcelSize, fit_problems
from easylocker_rules.custody import LegKind

Service = Literal["SAME_DAY", "NEXT_DAY", "STANDARD"]


@dataclass(frozen=True)
class RuleVersion:
    rule_id: str
    version: int

    def __post_init__(self) -> None:
        require_text(self.rule_id, "a price rule id")
        if self.version < 1:
            raise InvalidParcelDataError("a price rule version starts at 1")


@dataclass(frozen=True)
class PriceLine:
    label: str
    amount: Money
    payee_organisation_id: str
    rule: RuleVersion


@dataclass(frozen=True)
class LegPlan:
    id: str
    kind: LegKind
    from_place: Place
    to_place: Place
    price: Money
    payee_organisation_id: str | None = None

    def __post_init__(self) -> None:
        require_text(self.id, "a leg id")


@dataclass(frozen=True)
class Price:
    """What the parcel costs, kept as it was quoted."""

    quote_id: str
    total: Money
    platform_fee: Money
    lines: tuple[PriceLine, ...]
    liability_cap: Money | None = None
    """The most we pay when it is lost or damaged, as the quote said. None on a parcel booked
    before this was kept."""
    asked: Money | None = None
    """What the seller was asked at booking. None on a parcel booked before this was kept."""

    @property
    def owed(self) -> Money:
        """What the seller pays before the parcel travels. This is the only place that says so,
        with its twin for lists in `queries.py`. It says nothing about whose money it is."""
        return self.platform_fee if self.asked is None else self.asked


def require_fit(size: ParcelSize, limit: ParcelSize) -> None:
    problems = fit_problems(size, limit)
    if problems:
        raise ParcelDoesNotFitError(problems)


@dataclass(frozen=True)
class ChosenOption:
    """One option of a quote the server made. Nothing in it comes from the client."""

    quote_id: str
    service: Service
    destination: Destination
    size_limit: ParcelSize
    expires_at: datetime
    total: Money
    platform_fee: Money
    price_lines: tuple[PriceLine, ...]
    legs: tuple[LegPlan, ...]
    liability_cap: Money | None = None

    def __post_init__(self) -> None:
        require_text(self.quote_id, "a quote id")
        require_member(self.service, Service, "a service")
        require_aware(self.expires_at)
        if not self.price_lines or self.total != reduce(
            add, (line.amount for line in self.price_lines)
        ):
            raise InvalidParcelDataError("the price lines do not add up to the total")
        if not self.total.covers(self.platform_fee):
            raise InvalidParcelDataError("the platform fee is more than the total")
        if any(leg.price.currency != self.total.currency for leg in self.legs):
            raise InvalidParcelDataError("the legs are priced in another currency")
        self._require_connected_route()

    def _require_connected_route(self) -> None:
        kinds = [leg.kind for leg in self.legs]
        if (
            not kinds
            or kinds[-1] != "FINAL"
            or kinds.count("FINAL") != 1
            or "RETURN" in kinds
            or "COLLECT" in kinds[1:]
        ):
            raise InvalidParcelDataError("a route is collect, line hauls, then one final leg")
        if self.legs[0].from_place.kind != "SELLER":
            raise InvalidParcelDataError("the route does not start at the seller")
        if self.legs[-1].to_place != self.destination.place:
            raise InvalidParcelDataError("the route does not end at the destination")
        if any(before.to_place != after.from_place for before, after in pairwise(self.legs)):
            raise InvalidParcelDataError("the route has a gap between two legs")
        if len({leg.id for leg in self.legs}) != len(self.legs):
            raise InvalidParcelDataError("two legs share an id")

    def price(self, *, seller_pays_first: bool) -> Price:
        """The whole price, or nothing while no seller is asked for money."""
        return Price(
            self.quote_id,
            self.total,
            self.platform_fee,
            self.price_lines,
            self.liability_cap,
            self.total if seller_pays_first else Money.zero(self.total.currency),
        )

    def require_usable(self, size: ParcelSize, now: datetime) -> None:
        if now >= self.expires_at:
            raise QuoteExpiredError("the quote is no longer valid")
        require_fit(size, self.size_limit)
