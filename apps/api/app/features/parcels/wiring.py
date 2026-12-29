import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.features.holds.queries import counts_until
from app.features.holds.wiring import LIFTED, HoldProgress, HoldScope
from app.features.parcels.adapters import (
    RandomTrackingNumbers,
    SqlAddresses,
    SqlCollectionAddresses,
    SqlParcelHistory,
    SqlParcels,
    SqlSavedRecipients,
    SqlSellerRecords,
)
from app.features.parcels.commands.booking import BookingPartners, BookParcelHandler
from app.features.parcels.commands.changes import CancelParcelHandler, RequestReturnHandler
from app.features.parcels.commands.collection_address import CollectionAddressHandler
from app.features.parcels.commands.deadlines import Expiring, HeldParcel
from app.features.parcels.commands.disclosure import DisclosureLog, Shown
from app.features.parcels.commands.dispatching import DispatchHandler
from app.features.parcels.commands.holding import HoldNews, ParcelsOnHold
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.more_time import MoreTime
from app.features.parcels.commands.new_sellers import NewSellerLimits
from app.features.parcels.commands.not_asked import SellerDidNotAsk
from app.features.parcels.commands.outages import (
    PlaceOutages,
    WaitingThere,
    news_for_recipient,
)
from app.features.parcels.commands.places import PlaceKeeper, SecurePlaceHandler
from app.features.parcels.commands.recipients import AddAddressHandler, RecipientHandler
from app.features.parcels.commands.redirecting import CollectHereHandler
from app.features.parcels.commands.refused import (
    SendingRefusedBack,
    put_back_notice,
    refused_notice,
    sealed_notice,
)
from app.features.parcels.commands.refusing import Refusing
from app.features.parcels.commands.seller_limits import SellerLimitsHandler
from app.features.parcels.commands.throttle import BookingThrottle
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import (
    Arrivals,
    Capacity,
    CodeStandings,
    LimitChanges,
    Locations,
    MoreTimeRules,
    Objections,
    Outages,
    Parties,
    PaymentStandings,
    PayOnDelivery,
    PlaceLost,
    PlaceNews,
    PutBackParcel,
    Quotes,
    RecipientStandings,
    RefusalAnswers,
    RefusalDoubts,
    RefusedParcel,
    ReturnLegs,
    Riders,
    RulesOfSellers,
    SealedParcel,
    Sellers,
    TrackingNumbers,
    VisitRulesInForce,
)
from app.features.parcels.queries import (
    CollectionAddressQueries,
    ContactCard,
    ParcelDetail,
    ParcelFilter,
    ParcelQueries,
    ParcelSummary,
    RecipientCard,
    RecipientQueries,
    SellerLimitQueries,
    covered_by,
    overdue_for_collection,
    parcel_as_held,
    planned_return,
    refused_since,
    waiting_at,
)
from app.features.settings.queries import DELIVERY_REFUSED_GOES_BACK_MINUTES, SqlSettingValues
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.limits import RateLimiter
from app.shared.pagination import Page, PageRequest
from app.shared.standing import IsOwn
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork

COUNTRY = "KE"
ZONE = ZoneInfo("Africa/Nairobi")
"""Whose midnight starts a new day of bookings."""


@dataclass(frozen=True)
class ParcelPartners:
    """What other features supply. Each is made for the session of the transaction it joins, so a
    hold and the parcel it is for commit together."""

    quotes: Callable[[Session, datetime], Quotes]
    capacity: Callable[[UnitOfWork], Capacity]
    locations: Callable[[Session, datetime], Locations]
    standings: Callable[[Session], RecipientStandings]
    parties: Callable[[Session], Parties]
    return_legs: Callable[[Session, datetime], ReturnLegs]
    riders: Callable[[Session, datetime], Riders]
    sellers: Callable[[Session], Sellers]
    rules: Callable[[Session, datetime], RulesOfSellers]
    limit_changes: Callable[[UnitOfWork], LimitChanges]
    pay_on_delivery: Callable[[UnitOfWork], PayOnDelivery]
    payment_standings: Callable[[Session], PaymentStandings]
    codes: Callable[[Session, datetime], CodeStandings]
    visit_rules: Callable[[Session, datetime], VisitRulesInForce]
    arrivals: Callable[[UnitOfWork], Arrivals]
    outages: Callable[[Session], Outages]
    is_own: IsOwn
    objections: Callable[[UnitOfWork], Objections]
    refusals: Callable[[Session, datetime], RefusalAnswers]
    doubts: Callable[[UnitOfWork], RefusalDoubts]
    more_time: Callable[[UnitOfWork], MoreTimeRules]


def _tracking_numbers() -> TrackingNumbers:
    return RandomTrackingNumbers(secrets.randbelow)


def parcels(uow: UnitOfWork) -> SqlParcels:
    return SqlParcels(uow.session, uow.context.now)


def journal(uow: UnitOfWork) -> ParcelJournal:
    return ParcelJournal(SqlParcelHistory(uow.session, uow.context), uow.audit, uow.outbox)


def hold_parcel(uow: UnitOfWork, parcel_id: UUID) -> HeldParcel | None:
    saved = parcels(uow)
    parcel = saved.get_for_custody(parcel_id)
    return HeldParcel(uow.context, saved, journal(uow), parcel) if parcel else None


def booking_throttle(limiter: RateLimiter) -> BookingThrottle:
    return BookingThrottle(limiter)


def _place_keeper(uow: UnitOfWork, partners: ParcelPartners) -> PlaceKeeper:
    return PlaceKeeper(partners.capacity(uow), partners.locations(uow.session, uow.context.now()))


def book_parcel(
    uow: UnitOfWork, partners: ParcelPartners, throttle: BookingThrottle
) -> BookParcelHandler:
    now, stored = uow.context.now(), parcels(uow)
    return BookParcelHandler(
        uow.context,
        ParcelPolicy(),
        stored,
        SqlAddresses(uow.session),
        SqlCollectionAddresses(uow.session),
        NewSellerLimits(stored, ZONE),
        _tracking_numbers(),
        BookingPartners(
            partners.quotes(uow.session, now),
            _place_keeper(uow, partners),
            partners.locations(uow.session, now),
            partners.standings(uow.session),
            partners.sellers(uow.session),
            partners.rules(uow.session, now),
            partners.pay_on_delivery(uow),
        ),
        journal(uow),
        throttle,
        country=COUNTRY,
    )


def secure_place(uow: UnitOfWork, partners: ParcelPartners) -> SecurePlaceHandler:
    return SecurePlaceHandler(
        uow.context, ParcelPolicy(), parcels(uow), _place_keeper(uow, partners)
    )


def lost_place(uow: UnitOfWork, partners: ParcelPartners, parcel_id: UUID) -> PlaceLost | None:
    """What to tell the seller, or None when there is nothing to tell any more."""
    parcel = parcels(uow).get_for_custody(parcel_id)
    if parcel is None or not parcel.needs_its_place:
        return None
    if partners.capacity(uow).holds_place(parcel.id):
        return None
    record = parcel.record
    return PlaceLost(UUID(record.seller_organisation_id), parcel_id, record.tracking_number.value)


def place_outages(uow: UnitOfWork, partners: ParcelPartners) -> PlaceOutages:
    return PlaceOutages(
        uow.context,
        parcels(uow),
        WaitingThere(partial(waiting_at, uow.session)),
        partners.outages(uow.session),
        journal(uow),
        uow.outbox,
    )


def tell_of_hold(uow: UnitOfWork, hold_id: UUID) -> bool:
    """Some of the parcels it covers. False when all of them have heard."""
    progress = HoldProgress(uow.session)
    hold = progress.take(hold_id)
    if hold is None or hold.in_force_since is None:
        return False
    covered = partial(covered_by, uow.session, HoldScope(hold.scope), hold.subject_id)
    is_over = hold.status == LIFTED

    def until(parcel_id: UUID) -> datetime | None:
        held = parcel_as_held(uow.session, parcel_id)
        return counts_until(uow.session, held, hold) if held else None

    telling = ParcelsOnHold(uow.context, parcels(uow), journal(uow), uow.outbox, covered, until)
    last = telling.tell_some(HoldNews(hold.in_force_since, is_over, hold.settled_through))
    if last is not None:
        progress.came_to(hold_id, last)
    elif is_over:
        progress.settle(hold_id, uow.context.now())
    return last is not None


def more_time(uow: UnitOfWork, partners: ParcelPartners) -> MoreTime:
    session, now = uow.session, uow.context.now()
    return MoreTime(
        uow.context,
        parcels(uow),
        partners.locations(session, now),
        partners.outages(session),
        partners.more_time(uow),
        journal(uow),
        uow.outbox,
    )


def refused_parcel(uow: UnitOfWork, parcel_id: UUID) -> RefusedParcel | None:
    return refused_notice(parcels(uow), parcel_id)


def put_back_parcel(uow: UnitOfWork, parcel_id: UUID) -> PutBackParcel | None:
    return put_back_notice(parcels(uow), parcel_id)


def sealed_parcel(uow: UnitOfWork, parcel_id: UUID) -> SealedParcel | None:
    return sealed_notice(parcels(uow), parcel_id)


def place_news(
    uow: UnitOfWork, partners: ParcelPartners, parcel_id: UUID, *, is_back: bool
) -> PlaceNews | None:
    locations = partners.locations(uow.session, uow.context.now())
    return news_for_recipient(parcels(uow), locations, parcel_id, is_back=is_back)


def was_taken_in_after_all(uow: UnitOfWork, parcel_id: UUID) -> bool:
    """Its seller cancelled it, and somebody has it all the same."""
    parcel = parcels(uow).get_for_custody(parcel_id)
    return parcel is not None and parcel.status != "CANCELLED"


def cancel_parcel(uow: UnitOfWork, partners: ParcelPartners) -> CancelParcelHandler:
    return CancelParcelHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partners.payment_standings(uow.session),
        journal(uow),
        Uninvolved(partial(partners.is_own, uow.session)),
    )


def refusing(uow: UnitOfWork) -> Refusing:
    return Refusing(uow.context, parcels(uow), journal(uow))


def request_return(uow: UnitOfWork, partners: ParcelPartners) -> RequestReturnHandler:
    return RequestReturnHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partners.locations(uow.session, uow.context.now()),
        partners.return_legs(uow.session, uow.context.now()),
        partners.payment_standings(uow.session),
        partners.refusals(uow.session, uow.context.now()),
        journal(uow),
        Uninvolved(partial(partners.is_own, uow.session)),
        visits=partners.visit_rules(uow.session, uow.context.now()).visits(),
    )


def seller_did_not_ask(uow: UnitOfWork, partners: ParcelPartners) -> SellerDidNotAsk:
    return SellerDidNotAsk(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partial(planned_return, uow.session),
        partners.objections(uow),
        uow.audit,
    )


def collect_here(uow: UnitOfWork, partners: ParcelPartners) -> CollectHereHandler:
    return CollectHereHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partners.locations(uow.session, uow.context.now()),
        partners.arrivals(uow),
        journal(uow),
        Uninvolved(partial(partners.is_own, uow.session)),
    )


def dispatch(uow: UnitOfWork, partners: ParcelPartners) -> DispatchHandler:
    return DispatchHandler(
        uow.context,
        ParcelPolicy(),
        parcels(uow),
        partners.riders(uow.session, uow.context.now()),
        journal(uow),
        Uninvolved(partial(partners.is_own, uow.session)),
    )


def add_address(uow: UnitOfWork) -> AddAddressHandler:
    return AddAddressHandler(uow.context, ParcelPolicy(), SqlAddresses(uow.session), uow.audit)


def collection_address(uow: UnitOfWork) -> CollectionAddressHandler:
    return CollectionAddressHandler(
        uow.context,
        ParcelPolicy(),
        SqlCollectionAddresses(uow.session),
        SqlAddresses(uow.session),
        uow.audit,
    )


def seller_limits(uow: UnitOfWork, partners: ParcelPartners) -> SellerLimitsHandler:
    return SellerLimitsHandler(
        uow.context,
        ParcelPolicy(),
        SqlSellerRecords(uow.session, partners.sellers(uow.session)),
        partners.limit_changes(uow),
        uow.audit,
    )


def seller_limit_queries(
    session: Session, partners: ParcelPartners, now: datetime
) -> SellerLimitQueries:
    return SellerLimitQueries(
        ParcelPolicy(),
        SqlSellerRecords(session, partners.sellers(session)),
        partners.rules(session, now),
    )


def collection_address_queries(session: Session) -> CollectionAddressQueries:
    return CollectionAddressQueries(session, ParcelPolicy())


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
        partners.payment_standings(session),
        partners.refusals(session, now),
        country=COUNTRY,
        attempt_limit=partners.visit_rules(session, now).visits().attempt_limit,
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
    log, kind = DisclosureLog(uow.context, uow.audit), queries.search_kind(wanted)
    log.listed("parcels", shown, kind)
    if not shown:
        log.searched_in_vain("parcels", ParcelPolicy().read_parcels(uow.context.actor), kind)
    return page


def show_parcel(uow: UnitOfWork, partners: ParcelPartners, parcel_id: UUID) -> ParcelDetail:
    queries = parcel_queries(uow.session, partners, uow.context.now())
    found = queries.one(uow.context.actor, parcel_id)
    shown = Shown(found.row.id, found.row.organisation_id)
    DisclosureLog(uow.context, uow.audit).opened("parcels", shown)
    return found


def show_contact(uow: UnitOfWork, partners: ParcelPartners, parcel_id: UUID) -> ContactCard:
    queries = parcel_queries(uow.session, partners, uow.context.now())
    found = queries.contact(uow.context.actor, parcel_id)
    shown = Shown(found.parcel_id, found.organisation_id)
    DisclosureLog(uow.context, uow.audit).told_the_contact("parcels", shown)
    return found


def show_recipients(
    uow: UnitOfWork, search: str | None, paging: PageRequest
) -> Page[RecipientCard]:
    queries = recipient_queries(uow.session)
    page = queries.page(uow.context.actor, search, paging)
    shown = [Shown(item.id, item.organisation_id) for item in page.items]
    kind = queries.search_kind(search)
    log = DisclosureLog(uow.context, uow.audit)
    log.listed("saved_recipients", shown, kind)
    if not shown:
        scope = ParcelPolicy().read_recipients(uow.context.actor)
        log.searched_in_vain("saved_recipients", scope, kind)
    return page


def show_recipient(uow: UnitOfWork, recipient_id: UUID) -> RecipientCard:
    found = recipient_queries(uow.session).one(uow.context.actor, recipient_id)
    shown = Shown(found.id, found.organisation_id)
    DisclosureLog(uow.context, uow.audit).opened("saved_recipients", shown)
    return found


def parcel_jobs(partners: ParcelPartners) -> list[Job]:
    def expire_overdue(transactions: Transactions, clock: Clock) -> int:
        """One transaction for each parcel. Those whose time stands still keep nobody waiting."""
        with transactions.sessions() as session:
            due = list(overdue_for_collection(session, clock.now()))
        expired = 0
        for parcel_id in due:
            with transactions.begin(job_context(clock)) as uow:
                expired += expiring(uow, partners).expire(parcel_id)
        return expired

    def send_refused_back(transactions: Transactions, clock: Clock) -> int:
        with transactions.sessions() as session:
            now = clock.now()
            stays = SqlSettingValues(session).value(DELIVERY_REFUSED_GOES_BACK_MINUTES, now)
            due = list(refused_since(session, now - timedelta(minutes=stays)))
        sent = 0
        for parcel_id in due:
            with transactions.begin(job_context(clock)) as uow:
                sent += SendingRefusedBack(
                    uow.context,
                    parcels(uow),
                    partners.payment_standings(uow.session),
                    partners.return_legs(uow.session, uow.context.now()),
                    partners.refusals(uow.session, uow.context.now()),
                    partners.doubts(uow),
                    journal(uow),
                ).send_back(parcel_id)
        return sent

    return [
        Job("parcels.expire_overdue", expire_overdue),
        Job("parcels.send_refused_back", send_refused_back),
    ]


def expiring(uow: UnitOfWork, partners: ParcelPartners) -> Expiring:
    return Expiring(
        uow.context,
        parcels(uow),
        partners.locations(uow.session, uow.context.now()),
        partners.payment_standings(uow.session),
        partners.codes(uow.session, uow.context.now()),
        partners.outages(uow.session),
        journal(uow),
    )
