from collections.abc import Collection, Sequence
from dataclasses import dataclass
from enum import Enum
from itertools import pairwise
from uuid import UUID, uuid4

from app.shared.areas import area_key
from app.shared.errors import ValidationFailed
from app.shared.money import Money

HEAVIEST_G = 1_000_000
MOST_RULES = 500


class Service(str, Enum):
    SAME_DAY = "same_day"
    NEXT_DAY = "next_day"
    STANDARD = "standard"


class LegKind(str, Enum):
    """What a rule prices. Pay at a point is not here: it is the commission in the point's
    terms."""

    COLLECT = "collect"
    LINE_HAUL = "line_haul"
    DOOR = "door"
    LOCKER_HANDLING = "locker_handling"
    RETURN = "return"
    PLATFORM_FEE = "platform_fee"


class CardKind(str, Enum):
    PARTY = "party"
    PLATFORM = "platform"


ALLOWED_LEGS = {
    CardKind.PARTY: frozenset(LegKind) - {LegKind.PLATFORM_FEE},
    CardKind.PLATFORM: frozenset({LegKind.PLATFORM_FEE}),
}


WHOLE_ONLY = "KES"
"""Sellers pay our fee by M-Pesa, so a fee with cents could not be paid at all."""


@dataclass(frozen=True)
class RuleTerms:
    """The price of one leg for parcels over weight_from_g and up to weight_to_g. A zone left out
    is any zone."""

    leg_kind: LegKind
    service: Service
    weight_from_g: int
    weight_to_g: int
    price: Money
    zone_from: str | None = None
    zone_to: str | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.weight_from_g < self.weight_to_g <= HEAVIEST_G:
            raise ValidationFailed(
                "A weight band ends above where it starts.", code="invalid_weight_band"
            )
        if any(zone is not None and not zone.strip() for zone in (self.zone_from, self.zone_to)):
            raise ValidationFailed("Leave a zone out to mean any zone.", code="invalid_zone")

    @property
    def zones(self) -> tuple[str | None, str | None]:
        return (
            None if self.zone_from is None else area_key(self.zone_from),
            None if self.zone_to is None else area_key(self.zone_to),
        )

    @property
    def position(self) -> tuple[str, ...]:
        """Rules that could clash end up next to each other."""
        zones = ("any" if zone is None else f"in {zone}" for zone in self.zones)
        return (self.leg_kind.value, self.service.value, *zones, f"{self.weight_from_g:07}")

    def clashes_with(self, other: "RuleTerms") -> bool:
        return (
            (self.leg_kind, self.service, self.zones)
            == (other.leg_kind, other.service, other.zones)
            and self.weight_from_g < other.weight_to_g
            and other.weight_from_g < self.weight_to_g
        )

    def covers(self, leg: "Leg", service: Service, weight_g: int) -> bool:
        zone_from, zone_to = self.zones
        return (
            self.leg_kind is leg.kind
            and self.service is service
            and self.weight_from_g < weight_g <= self.weight_to_g
            and zone_from in (None, area_key(leg.from_area))
            and zone_to in (None, area_key(leg.to_area))
        )


@dataclass(frozen=True)
class Leg:
    kind: LegKind
    from_area: str
    to_area: str


@dataclass(frozen=True)
class RateRule:
    """One rule of one set. A set never changes: a new set gets new rules with new ids."""

    id: UUID
    terms: RuleTerms


@dataclass(frozen=True)
class Rate:
    """A rule in force, with what a quote needs to know about its card."""

    rule_id: UUID
    rules_version: int
    card_id: UUID
    payee_organisation_id: UUID
    terms: RuleTerms


def _has_cents(terms: RuleTerms) -> bool:
    return terms.price.amount != terms.price.amount.to_integral_value()


def make_rules(kind: CardKind, currency: str, terms: Sequence[RuleTerms]) -> tuple[RateRule, ...]:
    if len(terms) > MOST_RULES:
        raise ValidationFailed(f"A rate card has at most {MOST_RULES} rules.", code="too_many")
    if kind is CardKind.PLATFORM and currency == WHOLE_ONLY and any(map(_has_cents, terms)):
        raise ValidationFailed(
            "Our fee is in whole shillings. M-Pesa takes no cents.", code="fee_not_whole"
        )
    if any(rule.leg_kind not in ALLOWED_LEGS[kind] for rule in terms):
        raise ValidationFailed(
            "This kind of rate card cannot price that leg.", code="leg_not_allowed"
        )
    if any(rule.price.currency != currency for rule in terms):
        raise ValidationFailed("A rate card has one currency.", code="mixed_currencies")
    in_order = sorted(terms, key=lambda rule: rule.position)
    if any(one.clashes_with(other) for one, other in pairwise(in_order)):
        raise ValidationFailed(
            "Two rules price the same leg, zones and weight.", code="overlapping_rules"
        )
    return tuple(RateRule(uuid4(), rule) for rule in terms)


def best_rate(
    rates: Collection[Rate], leg: Leg, service: Service, weight_g: int, payee: UUID | None = None
) -> Rate | None:
    """Each card offers its most exact rule, and the cheapest card wins. The ids settle a tie, so
    the same rules always give the same answer."""
    offers: dict[UUID, Rate] = {}
    for rate in rates:
        if payee not in (None, rate.payee_organisation_id):
            continue
        if not rate.terms.covers(leg, service, weight_g):
            continue
        known = offers.get(rate.card_id)
        if known is None or _exactness(rate) > _exactness(known):
            offers[rate.card_id] = rate
    return min(
        offers.values(),
        key=lambda rate: (rate.terms.price.amount, rate.card_id, rate.rule_id),
        default=None,
    )


def _exactness(rate: Rate) -> tuple[int, bool]:
    """A rule that names both zones beats one that names one, and from beats to."""
    zone_from, zone_to = rate.terms.zones
    return (zone_from is not None) + (zone_to is not None), zone_from is not None
