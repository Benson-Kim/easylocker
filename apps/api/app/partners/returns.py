"""Plans and prices the way back of a parcel."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.features.locations.queries import directory
from app.features.parcels.domain.quote import LegPlan
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.values import Place
from app.features.parcels.ports import ReturnNotPricedError
from app.features.pricing.wiring import parcel_quotes
from app.partners.booking import SERVICES, parcel_money

PRICED_AS = {theirs: ours for ours, theirs in SERVICES.items()}


class PricedReturns:
    """One leg from where the parcel is to its seller, whoever carries it and however often it
    changes hands. The price is that of the rate cards on the day it is planned."""

    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def plan(self, record: ParcelRecord) -> LegPlan:
        start = where_it_is(record)
        line = parcel_quotes(self._session, self._now).way_back(
            self._area(start, record),
            record.acceptance.pickup_area or "",
            PRICED_AS[record.service],
            record.size.weight_g,
            record.price.total.currency,
        )
        if line is None:
            raise ReturnNotPricedError
        return LegPlan(
            str(uuid4()),
            "RETURN",
            start,
            Place("SELLER", record.seller_organisation_id),
            parcel_money(line.amount),
            str(line.payee_organisation_id),
        )

    def _area(self, start: Place, record: ParcelRecord) -> str:
        """Empty for an address, whose area nobody keeps. Only a price for any area fits then."""
        if start.kind == "SELLER":
            return record.acceptance.pickup_area or ""
        if start.kind != "LOCATION":
            return ""
        found = directory(self._session, [UUID(start.id)], self._now)
        return found[0].area if found else ""


def where_it_is(record: ParcelRecord) -> Place:
    """A rider is on the way from the place where they took it."""
    if record.holder.kind == "LOCATION":
        return Place("LOCATION", record.holder.id)
    if record.holder.kind == "RIDER":
        ridden = [leg for leg in record.route.legs if leg.started_at is not None]
        if ridden:
            return ridden[-1].from_place
    return record.destination.place
