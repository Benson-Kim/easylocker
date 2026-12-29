from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.features.buyers.adapters import (
    ParcelsByContact,
    RandomVisitTokens,
    SqlLinks,
    SqlVisits,
    SqlWhatTheySaid,
    forget_expired,
)
from app.features.buyers.commands.entering import Doorkeeper, Entering, OpenVisit
from app.features.buyers.commands.following import Following
from app.features.buyers.commands.throttle import CodeThrottle, WayInThrottle
from app.features.buyers.policy import BuyerPolicy
from app.features.buyers.ports import CodesAgain, Denials, WhatBuyersSee
from app.features.buyers.queries import BuyerQueries
from app.features.identity.wiring import tell_staff_of_a_search
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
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


def buyer_queries(session: Session, partners: BuyerPartners, now: datetime) -> BuyerQueries:
    return BuyerQueries(partners.seen(session, now), SqlWhatTheySaid(session, now), now)


def code_throttle(limiter: RateLimiter) -> CodeThrottle:
    return CodeThrottle(limiter)


def way_in_throttle(limiter: RateLimiter, address: ClientAddress) -> WayInThrottle:
    return WayInThrottle(limiter, address.neighbourhood)


def forget_visits(transactions: Transactions, clock: Clock) -> int:
    with transactions.begin(job_context(clock)) as uow:
        return forget_expired(uow.session, clock.now(), FORGOTTEN_AT_ONCE)


FORGET_VISITS = Job("buyers.forget_visits", forget_visits)
