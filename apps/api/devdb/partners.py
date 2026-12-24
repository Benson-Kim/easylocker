from typing import Any

from app.features.parcels.fakes import FakePartners
from app.features.parcels.wiring import ParcelPartners
from app.partners import PARCEL_PARTNERS
from app.partners.organisations import RegisteredSellers


def _always(partner: Any) -> Any:
    return lambda *_: partner


def stand_ins(fakes: FakePartners) -> ParcelPartners:
    """Partners held in memory, for tests of the parcels feature alone."""
    return ParcelPartners(
        quotes=_always(fakes.quotes),
        capacity=_always(fakes.capacity),
        locations=_always(fakes.locations),
        standings=_always(fakes.standings),
        parties=_always(fakes.parties),
        return_legs=_always(fakes.return_legs),
        sellers=RegisteredSellers,
        rules=_always(fakes.rules),
        limit_changes=PARCEL_PARTNERS.limit_changes,
    )
