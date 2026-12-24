"""The one place that decides who answers what the parcels feature asks of other features. The
answers are the same in every environment."""

from app.features.capacity.wiring import capacity_commands
from app.features.parcels.wiring import ParcelPartners
from app.features.settings.queries import SqlSettingValues
from app.features.settings.wiring import setting_commands
from app.partners.booking import BookableQuotes
from app.partners.organisations import IdentityParties, NoFlaggedRecipients, RegisteredSellers
from app.partners.places import DirectoryOfPlaces, HeldPlaces, NoReturnRoutes
from app.partners.seller_rules import LimitsAsSettings, RulesFromSettings

PARCEL_PARTNERS = ParcelPartners(
    quotes=BookableQuotes,
    capacity=lambda uow: HeldPlaces(capacity_commands(uow)),
    locations=DirectoryOfPlaces,
    standings=lambda session: NoFlaggedRecipients(),
    parties=IdentityParties,
    return_legs=lambda session: NoReturnRoutes(),
    sellers=RegisteredSellers,
    rules=RulesFromSettings,
    limit_changes=lambda uow: LimitsAsSettings(
        SqlSettingValues(uow.session), setting_commands(uow)
    ),
)
