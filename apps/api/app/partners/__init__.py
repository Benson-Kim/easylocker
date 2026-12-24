"""The one place that decides who answers what the parcels and custody features ask of other
features. The answers are the same in every environment."""

from app.features.capacity.wiring import capacity_commands
from app.features.custody.wiring import CustodyPartners
from app.features.parcels.wiring import ParcelPartners
from app.partners.booking import BookableQuotes
from app.partners.custody import ParcelFacts, ParcelsForCustody
from app.partners.not_built import NoCompartments, NoFeePaid, NoGrants, NoPaperCodes
from app.partners.organisations import (
    IdentityParties,
    NoFlaggedRecipients,
    RegisteredSellers,
    StaffApprovers,
)
from app.partners.places import DirectoryOfPlaces, HeldPlaces, NoReturnRoutes, OccupiedPlaces

PARCEL_PARTNERS = ParcelPartners(
    quotes=BookableQuotes,
    capacity=lambda uow: HeldPlaces(capacity_commands(uow)),
    locations=DirectoryOfPlaces,
    standings=lambda session: NoFlaggedRecipients(),
    parties=IdentityParties,
    return_legs=lambda session: NoReturnRoutes(),
    sellers=RegisteredSellers,
)

PARCEL_FACTS = ParcelFacts(
    payments=lambda session: NoFeePaid(),
    places=lambda uow: OccupiedPlaces(uow.session, capacity_commands(uow)),
    sites=lambda session: NoCompartments(),
    approvers=StaffApprovers,
)
CUSTODY_PARTNERS = CustodyPartners(
    parcels=lambda uow: ParcelsForCustody(uow, PARCEL_FACTS),
    grants=lambda session: NoGrants(),
    papers=lambda session: NoPaperCodes(),
    compartments=lambda session: NoCompartments(),
)
