from sqlalchemy.orm import Session

from app.features.buyers.adapters import (
    ParcelsByContact,
    RandomVisitTokens,
    SqlLinks,
    SqlVisits,
    forget_expired,
)
from app.features.buyers.commands.entering import Doorkeeper, Entering, OpenVisit
from app.features.buyers.commands.throttle import WayInThrottle
from app.features.buyers.policy import BuyerPolicy
from app.features.identity.wiring import tell_staff_of_a_search
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.limits import RateLimiter
from app.shared.network import ClientAddress
from app.shared.request_context import RequestContext
from app.shared.secret import Secret
from app.shared.uow import Transactions, UnitOfWork

FORGOTTEN_AT_ONCE = 1000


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


def way_in_throttle(limiter: RateLimiter, address: ClientAddress) -> WayInThrottle:
    return WayInThrottle(limiter, address.neighbourhood)


def forget_visits(transactions: Transactions, clock: Clock) -> int:
    with transactions.begin(job_context(clock)) as uow:
        return forget_expired(uow.session, clock.now(), FORGOTTEN_AT_ONCE)


FORGET_VISITS = Job("buyers.forget_visits", forget_visits)
