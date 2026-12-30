from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, and_, or_, select, true
from sqlalchemy.orm import Session

from app.features.capacity.queries import OpenDestinations
from app.features.compliance.queries import days_to_cover, licences_of
from app.features.identity.queries import stopped_organisations
from app.features.locations.queries import (
    BookableLocation,
    LocationKind,
    SqlLocationsForBooking,
    hubs_for,
)
from app.features.pricing.domain.quoting import (
    AskedOption,
    ChosenAgain,
    DestinationKind,
    Handling,
    PriceLine,
    Quote,
    QuotedCarrier,
    QuotedOption,
    QuotedPlace,
    QuoteRequest,
    Route,
    compose,
    expiry,
    pick,
    price_line,
    route_between,
)
from app.features.pricing.domain.rate_card import CardStatus
from app.features.pricing.domain.rates import (
    CardKind,
    Leg,
    LegKind,
    Rate,
    RuleTerms,
    Service,
    best_rate,
)
from app.features.pricing.policy import PricingPolicy
from app.features.pricing.tables import RateCardRow, RateRuleRow, to_rate, to_terms
from app.features.settings.queries import (
    LIABILITY_CAP_AMOUNT,
    PRICING_CURRENCY,
    PRICING_QUOTE_VALID_MINUTES,
    SqlSettingValues,
)
from app.shared.areas import area_key, known_area
from app.shared.errors import NotFound
from app.shared.money import Money
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import Reach, within

__all__ = [
    "ChosenAgain",
    "DestinationKind",
    "LegKind",
    "PriceLine",
    "Quote",
    "QuoteRequest",
    "QuotedCarrier",
    "QuotedOption",
    "RateCardQueries",
    "Route",
    "Service",
    "SqlParcelQuotes",
]

DESTINATION_OF = {
    LocationKind.POINT: DestinationKind.POINT,
    LocationKind.DESK: DestinationKind.POINT,
    LocationKind.LOCKER: DestinationKind.LOCKER,
}
"""A staffed desk hands parcels over as a point does."""


@dataclass(frozen=True)
class RateCardFilter:
    status: CardStatus | None = None
    kind: CardKind | None = None


@dataclass(frozen=True)
class NumberedRule:
    id: UUID
    terms: RuleTerms


@dataclass(frozen=True)
class RateCardDetails:
    id: UUID
    organisation_id: UUID
    kind: str
    name: str
    currency: str
    status: str
    effective_from: datetime | None
    effective_to: datetime | None
    rules_version: int
    version: int
    created_at: datetime
    updated_at: datetime
    rules: list[NumberedRule]


def _in_force(at: datetime) -> ColumnElement[bool]:
    """A card stops while its organisation is suspended, and counts again after that."""
    return and_(
        RateCardRow.organisation_id.not_in(stopped_organisations()),
        RateCardRow.status == CardStatus.PUBLISHED.value,
        RateCardRow.effective_from <= at,
        or_(RateCardRow.effective_to.is_(None), RateCardRow.effective_to > at),
    )


class RateCardQueries:
    def __init__(self, session: Session, policy: PricingPolicy) -> None:
        self._session = session
        self._policy = policy

    def page(self, actor: Actor, wanted: RateCardFilter, request: PageRequest) -> Page[RateCardRow]:
        statement = select(RateCardRow)
        if wanted.status:
            statement = statement.where(RateCardRow.status == wanted.status.value)
        if wanted.kind:
            statement = statement.where(RateCardRow.kind == wanted.kind.value)
        return fetch_page(
            self._session,
            within(statement, RateCardRow, self._policy.read(actor)),
            request,
            created_at=RateCardRow.created_at,
            row_id=RateCardRow.id,
        )

    def one(self, actor: Actor, card_id: UUID) -> RateCardDetails:
        return self._details(card_id, self._policy.read(actor))

    def published(self, actor: Actor, at: datetime, request: PageRequest) -> Page[RateCardRow]:
        """The cards in force, for anyone who may book."""
        self._policy.quote(actor)
        return fetch_page(
            self._session,
            within(select(RateCardRow), RateCardRow, _in_force(at)),
            request,
            created_at=RateCardRow.created_at,
            row_id=RateCardRow.id,
        )

    def published_one(self, actor: Actor, card_id: UUID, at: datetime) -> RateCardDetails:
        self._policy.quote(actor)
        return self._details(card_id, _in_force(at))

    def _details(self, card_id: UUID, reach: Reach) -> RateCardDetails:
        row = self._session.scalars(
            within(select(RateCardRow).where(RateCardRow.id == card_id), RateCardRow, reach)
        ).one_or_none()
        if row is None:
            raise NotFound("Rate card not found.")
        rules = self._session.scalars(
            within(select(RateRuleRow), RateRuleRow, RateRuleRow.rate_card_id == row.id)
            .where(RateRuleRow.rules_version == row.rules_version)
            .order_by(
                RateRuleRow.leg_kind,
                RateRuleRow.service,
                RateRuleRow.zone_from_key,
                RateRuleRow.zone_to_key,
                RateRuleRow.weight_from_g,
            )
        )
        return RateCardDetails(
            id=row.id,
            organisation_id=row.organisation_id,
            kind=row.kind,
            name=row.name,
            currency=row.currency,
            status=row.status,
            effective_from=row.effective_from,
            effective_to=row.effective_to,
            rules_version=row.rules_version,
            version=row.version,
            created_at=row.created_at,
            updated_at=row.updated_at,
            rules=[NumberedRule(rule.id, to_terms(rule, row.currency)) for rule in rules],
        )


class SqlParcelQuotes:
    """Implements ParcelQuotes, and answers the quote route."""

    def __init__(
        self,
        session: Session,
        now: datetime,
        settings: SqlSettingValues,
        destinations: OpenDestinations,
        places: SqlLocationsForBooking,
        policy: PricingPolicy,
    ) -> None:
        self._session = session
        self._now = now
        self._settings = settings
        self._destinations = destinations
        self._places = places
        self._policy = policy

    def quote(self, actor: Actor, request: QuoteRequest) -> Quote:
        self._policy.quote(actor)
        place = self._with_room(request.location_id)
        valid_for = self._valid_for()
        expires_at = expiry(self._now, valid_for)
        cap = self._liability_cap(expires_at - valid_for)
        return replace(self._priced(request, place, expires_at), liability_cap=cap)

    def chosen(self, option_id: str) -> ChosenAgain:
        """Prices the choice again from what is in force now. Room is not looked at: the hold
        decides that, under a lock."""
        valid_for = self._valid_for()
        asked = AskedOption.read(option_id, self._now, valid_for)
        place = self._accepting(asked.request.location_id)

        def priced_until(expires_at: datetime) -> QuotedOption:
            return pick(self._priced(asked.request, place, expires_at), asked.service)

        option = priced_until(asked.expires_at)
        stands = option.id == option_id
        return ChosenAgain(
            option=option if stands else priced_until(expiry(self._now, valid_for)),
            stands=stands,
            quoted_total=asked.total,
            liability_cap=self._liability_cap(asked.expires_at - valid_for),
            from_area=asked.request.from_area,
            to_area=_goal_area(asked.request, place),
            route=route_between(
                asked.request.from_area,
                _goal_area(asked.request, place),
                self._hubs(asked.request, place),
            ),
        )

    def way_back(
        self, from_area: str, to_area: str, service: Service, weight_g: int, currency: str
    ) -> PriceLine | None:
        """What a return costs today. None when no card in force prices it: it is then not free,
        it has no price. An area nobody knows is empty, and only a rule for any area fits it."""
        areas = {area_key(area) for area in (from_area, to_area) if area}
        rates = self._rates(areas, weight_g, currency, LegKind.RETURN)
        leg = Leg(LegKind.RETURN, from_area, to_area)
        return price_line(leg, best_rate(rates, leg, service, weight_g))

    def _liability_cap(self, quoted_at: datetime) -> Money:
        """What was in force when the quote was given. The client says when that was, and can
        only name a moment that a quote of its own could still come from."""
        amount = self._settings.value(LIABILITY_CAP_AMOUNT, quoted_at)
        return Money(amount, self._settings.value(PRICING_CURRENCY, self._now))

    def _valid_for(self) -> timedelta:
        minutes = self._settings.value(PRICING_QUOTE_VALID_MINUTES, self._now)
        return timedelta(minutes=minutes)

    def _priced(
        self, request: QuoteRequest, place: QuotedPlace | None, expires_at: datetime
    ) -> Quote:
        known_area(request.from_area)
        if request.to_area is not None:
            known_area(request.to_area)
        currency = self._settings.value(PRICING_CURRENCY, self._now)
        areas = {area_key(request.from_area)}
        areas |= {area_key(area) for area in (request.to_area, place and place.area) if area}
        rates = self._rates(areas, request.size.weight_g, currency)
        payees = {rate.payee_organisation_id for rate in rates}
        return compose(
            request,
            place,
            rates,
            self._hubs(request, place),
            currency,
            expires_at,
            self._licensed(payees),
        )

    def _licensed(self, organisations: Collection[UUID]) -> dict[UUID, QuotedCarrier]:
        days = days_to_cover(self._session, self._now)
        found = licences_of(self._session, organisations, days)
        return {
            organisation_id: QuotedCarrier(organisation_id, licence.holder_name, licence.number)
            for organisation_id, licence in found.items()
        }

    def _hubs(self, request: QuoteRequest, place: QuotedPlace | None) -> dict[str, UUID]:
        named = (request.from_area, request.to_area, place and place.area)
        return hubs_for(self._session, [area for area in named if area], self._now)

    def _with_room(self, location_id: UUID | None) -> QuotedPlace | None:
        found = self._destinations.find(location_id, self._now) if location_id else None
        return as_quoted(found) if found else None

    def _accepting(self, location_id: UUID | None) -> QuotedPlace | None:
        found = self._places.find(location_id, self._now) if location_id else None
        return as_quoted(found) if found and found.accepts_parcels else None

    def _rates(
        self, areas: set[str], weight_g: int, currency: str, only: LegKind | None = None
    ) -> Sequence[Rate]:
        """Every rule in force that could price this parcel between these areas."""
        statement = (
            select(RateRuleRow)
            .join(
                RateCardRow,
                and_(
                    RateCardRow.id == RateRuleRow.rate_card_id,
                    RateCardRow.rules_version == RateRuleRow.rules_version,
                ),
            )
            .where(
                RateCardRow.currency == currency,
                RateRuleRow.leg_kind == only.value if only else true(),
                RateRuleRow.weight_from_g < weight_g,
                RateRuleRow.weight_to_g >= weight_g,
                or_(RateRuleRow.zone_from_key.is_(None), RateRuleRow.zone_from_key.in_(areas)),
                or_(RateRuleRow.zone_to_key.is_(None), RateRuleRow.zone_to_key.in_(areas)),
            )
        )
        statement = within(
            within(statement, RateCardRow, _in_force(self._now)), RateRuleRow, true()
        )
        return [to_rate(row, currency) for row in self._session.scalars(statement)]


def _goal_area(request: QuoteRequest, place: QuotedPlace | None) -> str:
    return place.area if place else request.to_area or ""


def as_quoted(place: BookableLocation) -> QuotedPlace:
    kind = DESTINATION_OF[place.kind]
    handling = None
    if place.terms and kind is DestinationKind.POINT:
        handling = Handling(
            payee_organisation_id=place.organisation_id,
            commission=place.terms.commission,
            terms_id=place.terms.id,
            version=place.terms.version,
        )
    return QuotedPlace(
        id=place.id,
        kind=kind,
        organisation_id=place.organisation_id,
        area=place.area,
        max_parcel=place.max_parcel,
        handling=handling,
    )
