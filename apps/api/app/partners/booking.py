"""Turns a quote, which knows areas, into the option a parcel keeps, which knows a route."""

from collections.abc import Collection
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.features.parcels.domain import quote as parcel
from app.features.parcels.domain.money import Money as ParcelMoney
from app.features.parcels.domain.values import Place
from app.features.parcels.ports import Goal, NewPrice, OtherDestinationError, OtherPickupAreaError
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
        self._quotes = parcel_quotes(session, now)

    def chosen_option(
        self,
        quote_id: str,
        option_id: str,
        *,
        seller_organisation_id: str,
        pickup_area: str,
        goal: Goal,
    ) -> parcel.ChosenOption | NewPrice | None:
        try:
            chosen = self._quotes.chosen(option_id)
        except ValidationFailed:
            return None
        if area_key(chosen.from_area) != area_key(pickup_area):
            raise OtherPickupAreaError(chosen.from_area)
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
            liability_cap=parcel_money(chosen.liability_cap),
            legs=_route(chosen, Place("SELLER", seller_organisation_id), goal),
        )


def _route(chosen: pricing.ChosenAgain, seller: Place, goal: Goal) -> tuple[parcel.LegPlan, ...]:
    """One leg for each trip that is paid for. A trip that ends at the destination is the final
    one. A haul ends at a point or a locker, or, for a door, at the hub of the second area."""
    end, carriers = goal.destination.place, chosen.option.carriers
    paid = {line.kind: line for line in chosen.option.lines}
    collect = paid.get(pricing.LegKind.COLLECT.value)
    haul = paid.get(pricing.LegKind.LINE_HAUL.value)
    door = paid.get(pricing.LegKind.DOOR.value)
    if collect is None or (haul is None and door is None):
        only = collect or door
        return (_leg("FINAL", seller, end, only, carriers),) if only else ()
    first = Place("LOCATION", str(chosen.route.origin_hub))
    collected = _leg("COLLECT", seller, first, collect, carriers)
    if door is None:
        return (collected, _leg("FINAL", first, end, haul, carriers)) if haul else (collected,)
    last = Place("LOCATION", str(chosen.route.goal_hub))
    hauled = (_leg("LINE_HAUL", first, last, haul, carriers),) if haul else ()
    return (collected, *hauled, _leg("FINAL", last, end, door, carriers))


def _leads_to(chosen: pricing.ChosenAgain, goal: Goal) -> bool:
    location_id = goal.destination.location_id
    if location_id is not None:
        return chosen.option.location_id == UUID(location_id)
    to_a_door = chosen.option.destination_kind is pricing.DestinationKind.DOOR
    return to_a_door and area_key(chosen.to_area) == area_key(goal.area)


def _leg(
    kind: LegKind,
    start: Place,
    end: Place,
    line: pricing.PriceLine,
    carriers: Collection[pricing.QuotedCarrier],
) -> parcel.LegPlan:
    carrier = next(one for one in carriers if one.organisation_id == line.payee_organisation_id)
    return parcel.LegPlan(
        str(uuid4()),
        kind,
        start,
        end,
        parcel_money(line.amount),
        str(line.payee_organisation_id),
        parcel.Licensee(carrier.name, carrier.licence_number),
    )
