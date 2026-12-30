from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.buyers.adapters import (
    KeyedCheckCodes,
    ParcelsByContact,
    RandomVisitTokens,
    SqlLinks,
    SqlPhoneChecks,
    SqlVisits,
    SqlWhatTheySaid,
    forget_expired,
)
from app.features.buyers.commands.deciding import Deciding
from app.features.buyers.commands.entering import Doorkeeper, Entering, OpenVisit
from app.features.buyers.commands.following import Following
from app.features.buyers.commands.paying import Paying
from app.features.buyers.commands.proving import Proving
from app.features.buyers.commands.sending_checks import SendingChecks
from app.features.buyers.commands.throttle import (
    CheckThrottle,
    CodeThrottle,
    CollectorThrottle,
    ReportThrottle,
    WayInThrottle,
)
from app.features.buyers.policy import BuyerPolicy
from app.features.buyers.ports import (
    ChoosesMessages,
    CodesAgain,
    Denials,
    GivesMoreTime,
    RefusesParcels,
    TellsRecipients,
    WhatBuyersSee,
    WhatTheyPay,
)
from app.features.buyers.queries import BuyerQueries
from app.features.identity.wiring import tell_staff_of_a_search
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.keys import KeyRing
from app.shared.limits import RateLimiter
from app.shared.network import ClientAddress
from app.shared.request_context import RequestContext
from app.shared.secret import Secret
from app.shared.uow import Transactions, UnitOfWork

FORGOTTEN_AT_ONCE = 1000


@dataclass(frozen=True)
class BuyerPartners:
    """What other features supply, each for the transaction it joins."""

    seen: Callable[[Session, datetime], WhatBuyersSee]
    codes: Callable[[UnitOfWork], CodesAgain]
    denials: Callable[[UnitOfWork], Denials]
    refuses: Callable[[UnitOfWork], RefusesParcels]
    tells: Callable[[UnitOfWork], TellsRecipients]
    chooses: Callable[[UnitOfWork], ChoosesMessages]
    more_time: Callable[[UnitOfWork], GivesMoreTime]
    pays: Callable[[UnitOfWork], WhatTheyPay]
    tell_staff_of_many_checks: Callable[[UnitOfWork], None]


def find_visit(session: Session, context: RequestContext, token: Secret | None) -> OpenVisit | None:
    return Doorkeeper(
        context, ParcelsByContact(session), SqlVisits(session), RandomVisitTokens()
    ).find(token)


def entering(uow: UnitOfWork) -> Entering:
    parcels, visits = ParcelsByContact(uow.session), SqlVisits(uow.session)
    tokens = RandomVisitTokens()
    return Entering(
        uow.context,
        parcels,
        visits,
        SqlLinks(uow.session),
        tokens,
        Doorkeeper(uow.context, parcels, visits, tokens),
        uow.audit,
        BuyerPolicy(),
        lambda: tell_staff_of_a_search(uow),
    )


def following(uow: UnitOfWork, partners: BuyerPartners) -> Following:
    session, now = uow.session, uow.context.now()
    return Following(
        uow.context,
        SqlWhatTheySaid(session, now),
        partners.seen(session, now),
        partners.codes(uow),
        partners.denials(uow),
        uow.audit,
    )


def paying(uow: UnitOfWork, partners: BuyerPartners) -> Paying:
    return Paying(partners.seen(uow.session, uow.context.now()), partners.pays(uow))


def deciding(uow: UnitOfWork, partners: BuyerPartners) -> Deciding:
    session, now = uow.session, uow.context.now()
    return Deciding(
        uow.context,
        SqlWhatTheySaid(session, now),
        partners.seen(session, now),
        partners.refuses(uow),
        partners.codes(uow),
        partners.tells(uow),
        uow.audit,
    )


def proving(uow: UnitOfWork, partners: BuyerPartners, keys: KeyRing) -> Proving:
    session = uow.session
    return Proving(
        uow.context,
        entering(uow),
        SqlPhoneChecks(session),
        KeyedCheckCodes(keys),
        SqlVisits(session),
        RandomVisitTokens(),
        partners.seen(session, uow.context.now()),
        uow.outbox,
        uow.audit,
    )


def sending_checks(uow: UnitOfWork, partners: BuyerPartners) -> SendingChecks:
    return SendingChecks(
        uow.context,
        SqlPhoneChecks(uow.session),
        partners.tells(uow),
        lambda: partners.tell_staff_of_many_checks(uow),
    )


def live_phone_check(
    uow: UnitOfWork,
    keys: KeyRing,
    check_id: UUID,
    corrected_at: Callable[[UUID], datetime | None],
) -> tuple[Secret, datetime, str | None] | None:
    """The code of a check, until when it works and in which language. None when it does not work,
    or when a newer one was asked for."""
    checks = SqlPhoneChecks(uow.session)
    check = checks.with_id(check_id)
    newest = checks.newest_of(check.parcel_id) if check and check.parcel_id else None
    if check is None or check.parcel_id is None or newest is None or newest.id != check.id:
        return None
    if not check.is_live(uow.context.now(), corrected_at(check.parcel_id)):
        return None
    return KeyedCheckCodes(keys).of(check.id), check.expires_at, check.language


def buyer_queries(session: Session, partners: BuyerPartners, now: datetime) -> BuyerQueries:
    return BuyerQueries(partners.seen(session, now), SqlWhatTheySaid(session, now), now)


def code_throttle(limiter: RateLimiter) -> CodeThrottle:
    return CodeThrottle(limiter)


def check_throttle(limiter: RateLimiter) -> CheckThrottle:
    return CheckThrottle(limiter)


def collector_throttle(limiter: RateLimiter) -> CollectorThrottle:
    return CollectorThrottle(limiter)


def report_throttle(limiter: RateLimiter) -> ReportThrottle:
    return ReportThrottle(limiter)


def way_in_throttle(limiter: RateLimiter, address: ClientAddress) -> WayInThrottle:
    return WayInThrottle(limiter, address.neighbourhood)


def forget_visits(transactions: Transactions, clock: Clock) -> int:
    with transactions.begin(job_context(clock)) as uow:
        return forget_expired(uow.session, clock.now(), FORGOTTEN_AT_ONCE)


FORGET_VISITS = Job("buyers.forget_visits", forget_visits)
