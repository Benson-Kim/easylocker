import secrets
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.features.parcels.adapters import (
    RandomTrackingNumbers,
    SqlAddresses,
    SqlParcelHistory,
    SqlParcels,
    SqlSavedRecipients,
)
from app.features.parcels.commands.booking import BookingPartners, BookParcelHandler
from app.features.parcels.commands.changes import CancelParcelHandler, RequestReturnHandler
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.recipients import AddAddressHandler, RecipientHandler
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import (
    Capacity,
    Locations,
    Parties,
    Quotes,
    RecipientStandings,
    ReturnLegs,
    Sellers,
    TrackingNumbers,
)
from app.features.parcels.queries import ParcelQueries, RecipientQueries
from app.shared.uow import UnitOfWork

COUNTRY = "KE"
DELIVERY_ATTEMPT_LIMIT = 3


@dataclass(frozen=True)
class ParcelPartners:
    """What other features supply. Each is made for the session of the transaction it joins, so a
    hold and the parcel it is for commit together."""

    quotes: Callable[[Session], Quotes]
    capacity: Callable[[Session], Capacity]
    locations: Callable[[Session], Locations]
    standings: Callable[[Session], RecipientStandings]
    parties: Callable[[Session], Parties]
    return_legs: Callable[[Session], ReturnLegs]
    sellers: Callable[[Session], Sellers]


def _tracking_numbers() -> TrackingNumbers:
    return RandomTrackingNumbers(secrets.randbelow)


def parcels(uow: UnitOfWork) -> SqlParcels:
    return SqlParcels(uow.session, uow.context.now)


def journal(uow: UnitOfWork) -> ParcelJournal:
    return ParcelJournal(SqlParcelHistory(uow.session, uow.context), uow.audit, uow.outbox)


def book_parcel(uow: UnitOfWork, partners: ParcelPartners) -> BookParcelHandler:
    return BookParcelHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        SqlAddresses(uow.session),
        _tracking_numbers(),
        BookingPartners(
            partners.quotes(uow.session),
            partners.capacity(uow.session),
            partners.locations(uow.session),
            partners.standings(uow.session),
            partners.sellers(uow.session),
        ),
        journal(uow),
        country=COUNTRY,
    )


def cancel_parcel(uow: UnitOfWork) -> CancelParcelHandler:
    return CancelParcelHandler(uow.context, ParcelPolicy(), parcels(uow), journal(uow))


def request_return(uow: UnitOfWork, partners: ParcelPartners) -> RequestReturnHandler:
    return RequestReturnHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partners.locations(uow.session),
        partners.return_legs(uow.session),
        journal(uow),
        attempt_limit=DELIVERY_ATTEMPT_LIMIT,
    )


def add_address(uow: UnitOfWork) -> AddAddressHandler:
    return AddAddressHandler(uow.context, ParcelPolicy(), SqlAddresses(uow.session), uow.audit)


def saved_recipients(uow: UnitOfWork) -> RecipientHandler:
    return RecipientHandler(
        uow.context,
        ParcelPolicy(),
        SqlSavedRecipients(uow.session),
        SqlAddresses(uow.session),
        uow.audit,
        country=COUNTRY,
    )


def parcel_queries(session: Session, partners: ParcelPartners) -> ParcelQueries:
    return ParcelQueries(
        session,
        ParcelPolicy(),
        partners.locations(session),
        partners.parties(session),
        country=COUNTRY,
        attempt_limit=DELIVERY_ATTEMPT_LIMIT,
    )


def recipient_queries(session: Session) -> RecipientQueries:
    return RecipientQueries(session, ParcelPolicy(), country=COUNTRY)
