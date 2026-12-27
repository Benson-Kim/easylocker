import binascii
import json
from base64 import urlsafe_b64decode, urlsafe_b64encode
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from functools import reduce
from hashlib import sha256
from operator import add
from uuid import UUID, uuid4

from app.features.pricing.domain.rates import HEAVIEST_G, Leg, LegKind, Rate, Service, best_rate
from app.shared.areas import area_key
from app.shared.errors import Conflict, ValidationFailed
from app.shared.money import Money
from easylocker_rules import ParcelSize, fit_problems

POINT_HANDLING = "point_handling"
DIGEST_LENGTH = 64
LONGEST_AREA = 200
LONGEST_MM = 10_000


class DestinationKind(str, Enum):
    DOOR = "door"
    POINT = "point"
    LOCKER = "locker"


class NotOffered(str, Enum):
    NO_RATE = "no_rate"
    NO_ROUTE = "no_route"
    LOCATION_UNAVAILABLE = "location_unavailable"
    PARCEL_TOO_BIG = "parcel_too_big"
    NO_WAY_BACK = "no_way_back"
    NO_LICENSED_CARRIER = "no_licensed_carrier"


@dataclass(frozen=True)
class QuoteRequest:
    """to_area asks for delivery to a door, location_id for delivery to that location."""

    from_area: str
    size: ParcelSize
    to_area: str | None = None
    location_id: UUID | None = None

    def __post_init__(self) -> None:
        areas = [self.from_area] if self.to_area is None else [self.from_area, self.to_area]
        if any(not area.strip() for area in areas):
            raise ValidationFailed("An area needs a name.", code="invalid_area")
        if self.to_area is None and self.location_id is None:
            raise ValidationFailed(
                "Say which area or which location the parcel goes to.", code="no_destination"
            )


@dataclass(frozen=True)
class Handling:
    """What a point is paid under its terms. version is the version of the terms."""

    payee_organisation_id: UUID
    commission: Money
    terms_id: UUID
    version: int


@dataclass(frozen=True)
class QuotedPlace:
    """A location that takes parcels now and has room. handling is for points and desks; a
    locker is paid by its host's rate card."""

    id: UUID
    kind: DestinationKind
    organisation_id: UUID
    area: str
    max_parcel: ParcelSize
    handling: Handling | None


@dataclass(frozen=True)
class PriceLine:
    """rule_id and rule_version name the rate rule, or the terms of the point for handling."""

    kind: str
    from_area: str
    to_area: str
    amount: Money
    payee_organisation_id: UUID
    rule_id: UUID
    rule_version: int


@dataclass(frozen=True)
class QuotedCarrier:
    """Who carries the parcel on a part of its way, and under which courier licence."""

    organisation_id: UUID
    name: str
    licence_number: str


Licensed = Mapping[UUID, QuotedCarrier]
CARRIAGE = frozenset({LegKind.COLLECT, LegKind.LINE_HAUL, LegKind.DOOR, LegKind.RETURN})


@dataclass(frozen=True)
class QuotedOption:
    id: str
    destination_kind: DestinationKind
    location_id: UUID | None
    service: Service
    total: Money
    platform_fee: Money
    lines: tuple[PriceLine, ...]
    size: ParcelSize
    expires_at: datetime
    carriers: tuple[QuotedCarrier, ...]


@dataclass(frozen=True)
class MissingOption:
    destination_kind: DestinationKind | None
    location_id: UUID | None
    service: Service | None
    reason: NotOffered


@dataclass(frozen=True)
class Quote:
    """quote_id names one asking. It is stored nowhere: a booking keeps it, so that one asking
    books one parcel."""

    options: tuple[QuotedOption, ...] = ()
    missing: tuple[MissingOption, ...] = ()
    liability_cap: Money | None = None
    quote_id: UUID = field(default_factory=uuid4, compare=False)


@dataclass(frozen=True)
class ChosenAgain:
    """An option a client chose, priced again. When it does not stand, option is what the same
    choice costs now, under its own id. liability_cap is what the quote named."""

    option: QuotedOption
    stands: bool
    quoted_total: Money
    liability_cap: Money
    from_area: str
    to_area: str
    route: "Route"


@dataclass(frozen=True)
class Route:
    """The hubs that serve the two areas, and None for an area that no hub serves."""

    origin_hub: UUID | None
    goal_hub: UUID | None

    @property
    def between_hubs(self) -> bool:
        return self.origin_hub != self.goal_hub


@dataclass(frozen=True)
class _Goal:
    kind: DestinationKind
    area: str
    place: QuotedPlace | None = field(default=None)

    @property
    def location_id(self) -> UUID | None:
        return self.place.id if self.place else None


def compose(
    request: QuoteRequest,
    place: QuotedPlace | None,
    rates: Collection[Rate],
    hubs: Mapping[str, UUID],
    currency: str,
    expires_at: datetime,
    licensed: Licensed,
) -> Quote:
    """Prices every service to every destination asked for. An option with a leg nobody has a
    rate for is left out with the reason, never priced as if that leg were free. So is one whose
    way back nobody has a rate for: a parcel must be able to come home from every stop. hubs has
    the hub that serves each area, by area key. licensed has the carriers whose courier licence is
    in force: nobody else is offered for any part of the way, there or back."""
    options: list[QuotedOption] = []
    missing: list[MissingOption] = []
    goals: list[_Goal] = []
    if request.to_area is not None:
        goals.append(_Goal(DestinationKind.DOOR, request.to_area))
    if request.location_id is not None:
        if place is None:
            reason = NotOffered.LOCATION_UNAVAILABLE
            missing.append(MissingOption(None, request.location_id, None, reason))
        elif fit_problems(request.size, place.max_parcel):
            reason = NotOffered.PARCEL_TOO_BIG
            missing.append(MissingOption(place.kind, place.id, None, reason))
        else:
            goals.append(_Goal(place.kind, place.area, place))
    priced = [rate for rate in rates if rate.terms.price.currency == currency]
    usable = [rate for rate in priced if _may_carry(rate, licensed)]
    for goal in goals:
        legs = _legs(request.from_area, goal, route_between(request.from_area, goal.area, hubs))
        if legs is None:
            reason = NotOffered.NO_ROUTE
            missing.append(MissingOption(goal.kind, goal.location_id, None, reason))
            continue
        for service in Service:
            lines = _lines(request, goal, legs, service, usable, currency)
            if lines is None:
                unlicensed = _lines(request, goal, legs, service, priced, currency) is not None
                reason = NotOffered.NO_LICENSED_CARRIER if unlicensed else NotOffered.NO_RATE
                missing.append(MissingOption(goal.kind, goal.location_id, service, reason))
            elif not _comes_back(request, goal, service, usable):
                unlicensed = _comes_back(request, goal, service, priced)
                reason = NotOffered.NO_LICENSED_CARRIER if unlicensed else NotOffered.NO_WAY_BACK
                missing.append(MissingOption(goal.kind, goal.location_id, service, reason))
            else:
                options.append(_option(request, goal, service, lines, expires_at, licensed))
    return Quote(tuple(options), tuple(missing))


def _may_carry(rate: Rate, licensed: Licensed) -> bool:
    return rate.terms.leg_kind not in CARRIAGE or rate.payee_organisation_id in licensed


def route_between(origin: str, goal: str, hubs: Mapping[str, UUID]) -> Route:
    return Route(hubs.get(area_key(origin)), hubs.get(area_key(goal)))


def _legs(origin: str, goal: _Goal, route: Route) -> tuple[Leg, ...] | None:
    """What is paid for, or None when no hub can take the parcel on.

    Within an area one carrier takes the parcel all the way. When one hub serves both areas
    nothing is hauled between hubs, so nobody is paid for it: whoever collects the parcel takes
    it to the point, or to the hub where the last carrier picks it up for a door.
    """
    to_door = goal.kind is DestinationKind.DOOR
    if area_key(origin) == area_key(goal.area):
        return (Leg(LegKind.DOOR if to_door else LegKind.COLLECT, origin, goal.area),)
    if route.origin_hub is None or (to_door and route.goal_hub is None):
        return None
    door = Leg(LegKind.DOOR, goal.area, goal.area)
    if not route.between_hubs:
        if to_door:
            return Leg(LegKind.COLLECT, origin, origin), door
        return (Leg(LegKind.COLLECT, origin, goal.area),)
    collected = Leg(LegKind.COLLECT, origin, origin)
    hauled = Leg(LegKind.LINE_HAUL, origin, goal.area)
    return (collected, hauled, door) if to_door else (collected, hauled)


def _lines(
    request: QuoteRequest,
    goal: _Goal,
    legs: Collection[Leg],
    service: Service,
    rates: Collection[Rate],
    currency: str,
) -> tuple[PriceLine, ...] | None:
    weight = request.size.weight_g
    origin = request.from_area
    lines = [price_line(leg, best_rate(rates, leg, service, weight)) for leg in legs]
    if goal.kind is DestinationKind.LOCKER and goal.place:
        leg = Leg(LegKind.LOCKER_HANDLING, goal.area, goal.area)
        host = goal.place.organisation_id
        lines.append(price_line(leg, best_rate(rates, leg, service, weight, payee=host)))
    elif goal.place:
        lines.append(_handled(goal.place, currency))
    fee = Leg(LegKind.PLATFORM_FEE, origin, goal.area)
    lines.append(price_line(fee, best_rate(rates, fee, service, weight)))
    found = tuple(line for line in lines if line is not None)
    return found if len(found) == len(lines) else None


def _comes_back(
    request: QuoteRequest, goal: _Goal, service: Service, rates: Collection[Rate]
) -> bool:
    """Every hub and place on the route lies in one of its two areas."""
    home, weight = request.from_area, request.size.weight_g
    return all(
        best_rate(rates, Leg(LegKind.RETURN, stop, home), service, weight) is not None
        for stop in (home, goal.area)
    )


def price_line(leg: Leg, rate: Rate | None) -> PriceLine | None:
    if rate is None:
        return None
    return PriceLine(
        kind=leg.kind.value,
        from_area=leg.from_area,
        to_area=leg.to_area,
        amount=rate.terms.price,
        payee_organisation_id=rate.payee_organisation_id,
        rule_id=rate.rule_id,
        rule_version=rate.rules_version,
    )


def _handled(place: QuotedPlace, currency: str) -> PriceLine | None:
    handling = place.handling
    if handling is None or handling.commission.currency != currency:
        return None
    return PriceLine(
        kind=POINT_HANDLING,
        from_area=place.area,
        to_area=place.area,
        amount=handling.commission,
        payee_organisation_id=handling.payee_organisation_id,
        rule_id=handling.terms_id,
        rule_version=handling.version,
    )


def _option(
    request: QuoteRequest,
    goal: _Goal,
    service: Service,
    lines: tuple[PriceLine, ...],
    expires_at: datetime,
    licensed: Licensed,
) -> QuotedOption:
    fee = next(line for line in lines if line.kind == LegKind.PLATFORM_FEE.value)
    total = reduce(add, (line.amount for line in lines))
    asked = AskedOption(
        QuoteRequest(
            from_area=request.from_area,
            size=request.size,
            to_area=request.to_area if goal.place is None else None,
            location_id=goal.location_id,
        ),
        service,
        expires_at,
        total,
    )
    return QuotedOption(
        id=_digest(request, goal, service, lines) + asked.encoded(),
        destination_kind=goal.kind,
        location_id=goal.location_id,
        service=service,
        total=total,
        platform_fee=fee.amount,
        lines=lines,
        size=request.size,
        expires_at=expires_at,
        carriers=_carriers_on(lines, licensed),
    )


def _carriers_on(lines: tuple[PriceLine, ...], licensed: Licensed) -> tuple[QuotedCarrier, ...]:
    kinds = {kind.value for kind in CARRIAGE}
    named = dict.fromkeys(line.payee_organisation_id for line in lines if line.kind in kinds)
    return tuple(licensed[found] for found in named)


def _digest(
    request: QuoteRequest, goal: _Goal, service: Service, lines: tuple[PriceLine, ...]
) -> str:
    """Names everything the price depends on, so the booking finds the same option again only
    when nothing changed."""
    size = request.size
    facts = [
        area_key(request.from_area),
        area_key(goal.area),
        goal.kind.value,
        str(goal.location_id),
        service.value,
        [*size.sorted_sides(), size.weight_g],
        [
            [
                line.kind,
                str(line.amount.amount),
                line.amount.currency,
                str(line.payee_organisation_id),
                str(line.rule_id),
                line.rule_version,
            ]
            for line in lines
        ],
    ]
    return sha256(json.dumps(facts, separators=(",", ":")).encode()).hexdigest()


def expiry(now: datetime, valid_for: timedelta) -> datetime:
    return (now + valid_for).replace(microsecond=0)


@dataclass(frozen=True)
class AskedOption:
    """What an option id says was asked. A client could write one, so it proves nothing: the
    server prices the question again and never charges the total found here."""

    request: QuoteRequest
    service: Service
    expires_at: datetime
    total: Money

    def encoded(self) -> str:
        request, size = self.request, self.request.size
        facts = [
            int(self.expires_at.timestamp()),
            request.from_area,
            request.to_area,
            str(request.location_id) if request.location_id else None,
            self.service.value,
            [size.length_mm, size.width_mm, size.height_mm, size.weight_g],
            str(self.total.amount),
            self.total.currency,
        ]
        raw = json.dumps(facts, separators=(",", ":"), ensure_ascii=False)
        return urlsafe_b64encode(raw.encode()).decode().rstrip("=")

    @classmethod
    def read(cls, option_id: str, now: datetime, valid_for: timedelta) -> "AskedOption":
        """Refuses an option that is over, or that this server cannot have given."""
        asked = cls._decoded(option_id[DIGEST_LENGTH:], now)
        if asked is None or asked.expires_at > now + valid_for:
            raise ValidationFailed("That is not an option of a quote.", code="invalid_quote_option")
        if asked.expires_at <= now:
            raise Conflict("The quote is no longer valid. Ask for a new one.", code="quote_expired")
        return asked

    @classmethod
    def _decoded(cls, encoded: str, now: datetime) -> "AskedOption | None":
        try:
            raw = urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
            moment, from_area, to_area, location_id, service, sides, amount, currency = json.loads(
                raw
            )
            asked = cls(
                QuoteRequest(
                    from_area,
                    ParcelSize(*sides),
                    to_area,
                    UUID(location_id) if location_id is not None else None,
                ),
                Service(service),
                datetime.fromtimestamp(moment, now.tzinfo),
                Money(Decimal(amount), currency),
            )
            areas = [from_area] if to_area is None else [from_area, to_area]
            size = asked.request.size
            storable = (
                all(len(area) <= LONGEST_AREA and "\0" not in area for area in areas)
                and size.sorted_sides()[-1] <= LONGEST_MM
                and size.weight_g <= HEAVIEST_G
            )
            one_goal = (to_area is None) != (location_id is None)
            return asked if storable and one_goal and asked.encoded() == encoded else None
        except (
            ArithmeticError,
            AttributeError,
            OSError,
            RecursionError,
            TypeError,
            ValidationFailed,
            ValueError,
            binascii.Error,
        ):
            return None


def pick(quote: Quote, service: Service) -> QuotedOption:
    for option in quote.options:
        if option.service is service:
            return option
    reasons = {missing.reason for missing in quote.missing if missing.service in (None, service)}
    if NotOffered.NO_ROUTE in reasons:
        raise Conflict("Nobody can take a parcel to that area at the moment.", code="no_route")
    if NotOffered.NO_LICENSED_CARRIER in reasons:
        raise Conflict(
            "No carrier with a licence in force takes a parcel there at the moment.",
            code="no_licensed_carrier",
        )
    if NotOffered.NO_WAY_BACK in reasons:
        raise Conflict(
            "Nobody has set a price yet for bringing a parcel back from there. Try again later.",
            code="no_way_back",
        )
    raise Conflict("The price has changed. Ask for a new quote.", code="quote_changed")
