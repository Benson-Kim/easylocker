"""The one place that decides who answers what the parcels feature asks of other features. The
answers are the same in every environment."""

from app.features.capacity.wiring import capacity_commands
from app.features.parcels.wiring import ParcelPartners
from app.partners.booking import BookableQuotes
from app.partners.organisations import IdentityParties, NoFlaggedRecipients, RegisteredSellers
from app.partners.places import DirectoryOfPlaces, HeldPlaces, NoReturnRoutes

PARCEL_PARTNERS = ParcelPartners(
    quotes=BookableQuotes,
    capacity=lambda uow: HeldPlaces(capacity_commands(uow)),
    locations=DirectoryOfPlaces,
    standings=lambda session: NoFlaggedRecipients(),
    parties=IdentityParties,
    return_legs=lambda session: NoReturnRoutes(),
    sellers=RegisteredSellers,
)
