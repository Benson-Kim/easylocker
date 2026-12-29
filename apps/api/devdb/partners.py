from dataclasses import replace
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from app.features.custody.fakes import FakeCustodyPartners
from app.features.custody.wiring import CustodyPartners
from app.features.parcels.fakes import FakePartners
from app.features.parcels.wiring import ParcelPartners
from app.partners import PARCEL_FACTS, PARCEL_PARTNERS
from app.partners.answering import PeopleWhoAnswer, holders_spoken_for
from app.partners.custody import ParcelsForCustody
from app.partners.holding import HoldsNow
from app.partners.organisations import (
    ApprovedDecisions,
    NamesOfHolders,
    RegisteredRiders,
    RegisteredSellers,
    RidersAndPlaces,
)
from app.partners.own_parcels import is_own_parcel
from app.partners.places import FaultsOfPlaces
from app.partners.watching import WatchedParcels, WatchedRiders


class SellersWhoAgreed(RegisteredSellers):
    """Tests of parcels are not about terms."""

    def terms_standing(self, organisation_id: UUID, now: datetime) -> Literal["agreed"]:
        return "agreed"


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
        riders=RegisteredRiders,
        sellers=SellersWhoAgreed,
        rules=_always(fakes.rules),
        limit_changes=PARCEL_PARTNERS.limit_changes,
        pay_on_delivery=_always(fakes.payments),
        payment_standings=_always(fakes.payments),
        codes=_always(fakes.codes),
        visit_rules=_always(fakes.visit_rules),
        arrivals=_always(fakes.arrivals),
        outages=PARCEL_PARTNERS.outages,
        is_own=is_own_parcel,
        objections=PARCEL_PARTNERS.objections,
        refusals=PARCEL_PARTNERS.refusals,
        doubts=PARCEL_PARTNERS.doubts,
        more_time=PARCEL_PARTNERS.more_time,
    )


def custody_stand_ins(fakes: FakeCustodyPartners) -> CustodyPartners:
    """Real parcels, places and people. Only grants, paper codes and compartments are fakes."""
    facts = replace(PARCEL_FACTS, sites=_always(fakes.compartments))
    return CustodyPartners(
        parcels=lambda uow: ParcelsForCustody(uow, facts),
        grants=_always(fakes.grants),
        papers=_always(fakes.papers),
        compartments=_always(fakes.compartments),
        two_people=ApprovedDecisions,
        holders=RidersAndPlaces,
        faults=FaultsOfPlaces,
        holds=HoldsNow,
        names=NamesOfHolders,
        watched=WatchedParcels,
        people=WatchedRiders,
        is_own=is_own_parcel,
        answering=PeopleWhoAnswer,
        spoken_for=holders_spoken_for,
    )
