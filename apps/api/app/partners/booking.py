"""Turns a quote, which knows areas, into the option a parcel keeps, which knows a route."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.features.locations.queries import hub_for
from app.features.parcels.domain import quote as parcel
from app.features.parcels.domain.money import Money as ParcelMoney
from app.features.parcels.domain.values import Place
from app.features.parcels.ports import Goal, NewPrice, NoRouteError, OtherDestinationError
from app.features.pricing import queries as pricing
from app.features.pricing.wiring import parcel_quotes
from app.shared.areas import area_key
from app.shared.errors import ValidationFailed
from app.shared.money import Money
from easylocker_rules.custody import LegKind

SERVICES: dict[pricing.Service, parcel.Service] = {
    pricing.Service.SAME_DAY: "SAME_DAY",
    pricing.Service.NEXT_DAY: "NEXT_DAY",
    pricing.Service.STANDARD: "STANDARD",
}


def parcel_money(money: Money) -> ParcelMoney:
    return ParcelMoney(money.amount, money.currency)


class BookableQuotes:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._quotes = parcel_quotes(session, now)

    def chosen_option(
        self, quote_id: str, option_id: str, *, seller_organisation_id: str, goal: Goal
    ) -> parcel.ChosenOption | NewPrice | None:
        try:
            chosen = self._quotes.chosen(option_id)
        except ValidationFailed:
            return None
        if not _leads_to(chosen, goal):
            raise OtherDestinationError
        option = chosen.option
        if not chosen.stands:
            return NewPrice(
                quote_id=str(uuid4()),
                option_id=option.id,
                before=parcel_money(chosen.quoted_total),
                after=parcel_money(option.total),
            )
        return parcel.ChosenOption(
            quote_id=quote_id,
            service=SERVICES[option.service],
            destination=goal.destination,
            size_limit=option.size,
            expires_at=option.expires_at,
            total=parcel_money(option.total),
            platform_fee=parcel_money(option.platform_fee),
            price_lines=tuple(
                parcel.PriceLine(
                    line.kind,
                    parcel_money(line.amount),
                    str(line.payee_organisation_id),
                    parcel.RuleVersion(str(line.rule_id), line.rule_version),
                )
                for line in option.lines
            ),
            legs=self._route(chosen, Place("SELLER", seller_organisation_id), goal),
        )

    def _route(
        self, chosen: pricing.ChosenAgain, seller: Place, goal: Goal
    ) -> tuple[parcel.LegPlan, ...]:
        """Within an area one carrier goes from the seller to the destination. Between areas the
        parcel is collected to the hub of the first. The haul then ends at a point or a locker,
        or, for a door, at the hub of the second area, where the last carrier takes over. When
        one hub serves both areas there is nothing to haul between: the price line stays and the
        leg is left out."""
        end = goal.destination.place
        paid = {line.kind: line for line in chosen.option.lines}
        collect = paid.get(pricing.LegKind.COLLECT.value)
        haul = paid.get(pricing.LegKind.LINE_HAUL.value)
        door = paid.get(pricing.LegKind.DOOR.value)
        if haul is None or collect is None:
            only = collect or door
            return (_leg("FINAL", seller, end, only),) if only else ()
        first = self._hub(chosen.from_area)
        collected = _leg("COLLECT", seller, first, collect)
        if door is None:
            return (collected, _leg("FINAL", first, end, haul))
        last = self._hub(chosen.to_area)
        hauled = (_leg("LINE_HAUL", first, last, haul),) if first != last else ()
        return (collected, *hauled, _leg("FINAL", last, end, door))

    def _hub(self, area: str) -> Place:
        found = hub_for(self._session, area)
        if found is None:
            raise NoRouteError
        return Place("LOCATION", str(found))


def _leads_to(chosen: pricing.ChosenAgain, goal: Goal) -> bool:
    location_id = goal.destination.location_id
    if location_id is not None:
        return chosen.option.location_id == UUID(location_id)
    to_a_door = chosen.option.destination_kind is pricing.DestinationKind.DOOR
    return to_a_door and area_key(chosen.to_area) == area_key(goal.area)


def _leg(kind: LegKind, start: Place, end: Place, line: pricing.PriceLine) -> parcel.LegPlan:
    return parcel.LegPlan(
        str(uuid4()),
        kind,
        start,
        end,
        parcel_money(line.amount),
        str(line.payee_organisation_id),
    )
