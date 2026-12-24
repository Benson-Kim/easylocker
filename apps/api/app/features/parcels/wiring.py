import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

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
from app.features.parcels.commands.disclosure import DisclosureLog, Shown
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.recipients import AddAddressHandler, RecipientHandler
from app.features.parcels.commands.throttle import BookingThrottle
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
from app.features.parcels.queries import (
    ParcelDetail,
    ParcelFilter,
    ParcelQueries,
    ParcelSummary,
    RecipientCard,
    RecipientQueries,
)
from app.shared.limits import RateLimiter
from app.shared.pagination import Page, PageRequest
from app.shared.uow import UnitOfWork

COUNTRY = "KE"
DELIVERY_ATTEMPT_LIMIT = 3


@dataclass(frozen=True)
class ParcelPartners:
    """What other features supply. Each is made for the session of the transaction it joins, so a
    hold and the parcel it is for commit together."""

    quotes: Callable[[Session, datetime], Quotes]
    capacity: Callable[[UnitOfWork], Capacity]
    locations: Callable[[Session, datetime], Locations]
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


def booking_throttle(limiter: RateLimiter) -> BookingThrottle:
    return BookingThrottle(limiter)


def book_parcel(
    uow: UnitOfWork, partners: ParcelPartners, throttle: BookingThrottle
) -> BookParcelHandler:
    return BookParcelHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        SqlAddresses(uow.session),
        _tracking_numbers(),
        BookingPartners(
            partners.quotes(uow.session, uow.context.now()),
            partners.capacity(uow),
            partners.locations(uow.session, uow.context.now()),
            partners.standings(uow.session),
            partners.sellers(uow.session),
        ),
        journal(uow),
        throttle,
        country=COUNTRY,
    )


def cancel_parcel(uow: UnitOfWork) -> CancelParcelHandler:
    return CancelParcelHandler(uow.context, ParcelPolicy(), parcels(uow), journal(uow))


def request_return(uow: UnitOfWork, partners: ParcelPartners) -> RequestReturnHandler:
    return RequestReturnHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partners.locations(uow.session, uow.context.now()),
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


def parcel_queries(session: Session, partners: ParcelPartners, now: datetime) -> ParcelQueries:
    return ParcelQueries(
        session,
        ParcelPolicy(),
        partners.locations(session, now),
        partners.parties(session),
        country=COUNTRY,
        attempt_limit=DELIVERY_ATTEMPT_LIMIT,
    )


def recipient_queries(session: Session) -> RecipientQueries:
    return RecipientQueries(session, ParcelPolicy(), country=COUNTRY)


def show_parcels(
    uow: UnitOfWork, partners: ParcelPartners, wanted: ParcelFilter, paging: PageRequest
) -> Page[ParcelSummary]:
    """For a person. The record of who saw it commits before the page is sent."""
    queries = parcel_queries(uow.session, partners, uow.context.now())
    page = queries.page(uow.context.actor, wanted, paging)
    shown = [Shown(item.id, item.organisation_id) for item in page.items]
    DisclosureLog(uow.context, uow.audit).listed("parcels", shown, queries.search_kind(wanted))
    return page


def show_parcel(uow: UnitOfWork, partners: ParcelPartners, parcel_id: UUID) -> ParcelDetail:
    queries = parcel_queries(uow.session, partners, uow.context.now())
    found = queries.one(uow.context.actor, parcel_id)
    shown = Shown(found.row.id, found.row.organisation_id)
    DisclosureLog(uow.context, uow.audit).opened("parcels", shown)
    return found


def show_recipients(
    uow: UnitOfWork, search: str | None, paging: PageRequest
) -> Page[RecipientCard]:
    queries = recipient_queries(uow.session)
    page = queries.page(uow.context.actor, search, paging)
    shown = [Shown(item.id, item.organisation_id) for item in page.items]
    kind = queries.search_kind(search)
    DisclosureLog(uow.context, uow.audit).listed("saved_recipients", shown, kind)
    return page


def show_recipient(uow: UnitOfWork, recipient_id: UUID) -> RecipientCard:
    found = recipient_queries(uow.session).one(uow.context.actor, recipient_id)
    shown = Shown(found.id, found.organisation_id)
    DisclosureLog(uow.context, uow.audit).opened("saved_recipients", shown)
    return found
