from datetime import datetime

from sqlalchemy.orm import Session

from app.features.capacity.queries import OpenDestinations
from app.features.locations.queries import SqlLocationsForBooking
from app.features.pricing.adapters import CurrencyFromSettings, SqlRateCards
from app.features.pricing.commands import RateCardCommands
from app.features.pricing.policy import PricingPolicy
from app.features.pricing.queries import RateCardQueries, SqlParcelQuotes
from app.features.settings.queries import SqlSettingValues
from app.shared.uow import UnitOfWork


def rate_card_commands(uow: UnitOfWork) -> RateCardCommands:
    return RateCardCommands(
        uow.context,
        SqlRateCards(uow.session),
        CurrencyFromSettings(SqlSettingValues(uow.session)),
        uow.audit,
        PricingPolicy(),
    )


def rate_card_queries(session: Session) -> RateCardQueries:
    return RateCardQueries(session, PricingPolicy())


def parcel_quotes(session: Session, now: datetime) -> SqlParcelQuotes:
    return SqlParcelQuotes(
        session,
        now,
        SqlSettingValues(session),
        OpenDestinations(session),
        SqlLocationsForBooking(session),
        PricingPolicy(),
    )
