import json
from collections.abc import Collection, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from functools import reduce
from hashlib import sha256
from operator import add
from uuid import UUID

from app.features.pricing.domain.rates import Leg, LegKind, Rate, Service, best_rate
from app.shared.areas import area_key
from app.shared.errors import Conflict, ValidationFailed
from app.shared.money import Money
from easylocker_rules import ParcelSize, fit_problems

POINT_HANDLING = "point_handling"


class DestinationKind(str, Enum):
    DOOR = "door"
    POINT = "point"
    LOCKER = "locker"


class NotOffered(str, Enum):
    NO_RATE = "no_rate"
    LOCATION_UNAVAILABLE = "location_unavailable"
    PARCEL_TOO_BIG = "parcel_too_big"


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


@dataclass(frozen=True)
class MissingOption:
    destination_kind: DestinationKind | None
    location_id: UUID | None
    service: Service | None
    reason: NotOffered


@dataclass(frozen=True)
class Quote:
    options: tuple[QuotedOption, ...] = ()
    missing: tuple[MissingOption, ...] = ()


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
    currency: str,
    expires_at: datetime,
) -> Quote:
    """Prices every service to every destination asked for. An option with a leg nobody has a
    rate for is left out with the reason, never priced as if that leg were free."""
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
    usable = [rate for rate in rates if rate.terms.price.currency == currency]
    for goal in goals:
        for service in Service:
            lines = _lines(request, goal, service, usable, currency)
            if lines is None:
                reason = NotOffered.NO_RATE
                missing.append(MissingOption(goal.kind, goal.location_id, service, reason))
            else:
                options.append(_option(request, goal, service, lines, expires_at))
    return Quote(tuple(options), tuple(missing))


def _legs(origin: str, goal: _Goal) -> Iterator[Leg]:
    """Across town one carrier takes the parcel all the way. Between areas it is collected, hauled
    and, for a door, delivered."""
    to_door = goal.kind is DestinationKind.DOOR
    if area_key(origin) == area_key(goal.area):
        yield Leg(LegKind.DOOR if to_door else LegKind.COLLECT, origin, goal.area)
        return
    yield Leg(LegKind.COLLECT, origin, origin)
    yield Leg(LegKind.LINE_HAUL, origin, goal.area)
    if to_door:
        yield Leg(LegKind.DOOR, goal.area, goal.area)


def _lines(
    request: QuoteRequest,
    goal: _Goal,
    service: Service,
    rates: Collection[Rate],
    currency: str,
) -> tuple[PriceLine, ...] | None:
    weight = request.size.weight_g
    origin = request.from_area
    lines = [_priced(leg, best_rate(rates, leg, service, weight)) for leg in _legs(origin, goal)]
    if goal.kind is DestinationKind.LOCKER and goal.place:
        leg = Leg(LegKind.LOCKER_HANDLING, goal.area, goal.area)
        host = goal.place.organisation_id
        lines.append(_priced(leg, best_rate(rates, leg, service, weight, payee=host)))
    elif goal.place:
        lines.append(_handled(goal.place, currency))
    fee = Leg(LegKind.PLATFORM_FEE, origin, goal.area)
    lines.append(_priced(fee, best_rate(rates, fee, service, weight)))
    found = tuple(line for line in lines if line is not None)
    return found if len(found) == len(lines) else None


def _priced(leg: Leg, rate: Rate | None) -> PriceLine | None:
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
) -> QuotedOption:
    fee = next(line for line in lines if line.kind == LegKind.PLATFORM_FEE.value)
    return QuotedOption(
        id=_option_id(request, goal, service, lines, expires_at),
        destination_kind=goal.kind,
        location_id=goal.location_id,
        service=service,
        total=reduce(add, (line.amount for line in lines)),
        platform_fee=fee.amount,
        lines=lines,
        size=request.size,
        expires_at=expires_at,
    )


def _option_id(
    request: QuoteRequest,
    goal: _Goal,
    service: Service,
    lines: tuple[PriceLine, ...],
    expires_at: datetime,
) -> str:
    """Names everything the price depends on, so the booking finds the same option again only
    when nothing changed. It is not a secret and proves nothing: the server prices again."""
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
    digest = sha256(json.dumps(facts, separators=(",", ":")).encode()).hexdigest()
    return f"{int(expires_at.timestamp())}-{digest}"


def expiry(now: datetime, valid_for: timedelta) -> datetime:
    return (now + valid_for).replace(microsecond=0)


def expiry_of(option_id: str, now: datetime, valid_for: timedelta) -> datetime:
    """Reads the end of a quote back from an option id, and refuses one that is over or that this
    server cannot have given."""
    moment, _, digest = option_id.partition("-")
    if len(digest) != 64 or not (moment.isascii() and moment.isdigit()) or len(moment) > 11:
        raise ValidationFailed("That is not an option of a quote.", code="invalid_quote_option")
    expires_at = datetime.fromtimestamp(int(moment), now.tzinfo)
    if expires_at > now + valid_for:
        raise ValidationFailed("That is not an option of a quote.", code="invalid_quote_option")
    if expires_at <= now:
        raise Conflict("The quote is no longer valid. Ask for a new one.", code="quote_expired")
    return expires_at


def pick(quote: Quote, option_id: str) -> QuotedOption:
    for option in quote.options:
        if option.id == option_id:
            return option
    raise Conflict("The price has changed. Ask for a new quote.", code="quote_changed")
