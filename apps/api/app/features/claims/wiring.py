from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.claims.adapters import RulesFromSettings, SqlClaims
from app.features.claims.commands import ChasingClaims, ClaimCommands
from app.features.claims.policy import ClaimPolicy
from app.features.claims.ports import Parcels, ParcelsShown
from app.features.claims.queries import ClaimQueries, Payable, WholeClaim, parcel_of_claim, payable
from app.features.identity.wiring import TellAboutClaims
from app.features.settings.queries import CLAIMS_LOST_AFTER_WORKING_DAYS, SqlSettingValues
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.ports import AuditRecord, Subject
from app.shared.standing import IsOwn, NamesOf
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork

AT_ONCE = 100


@dataclass(frozen=True)
class ClaimPartners:
    parcels: Callable[[UnitOfWork], Parcels]
    shown: Callable[[Session], ParcelsShown]
    on_hold: Callable[[Session, Collection[UUID]], Collection[UUID]]
    is_own: IsOwn


def claim_commands(uow: UnitOfWork, partners: ClaimPartners) -> ClaimCommands:
    session = uow.session
    return ClaimCommands(
        uow.context,
        SqlClaims(session),
        partners.parcels(uow),
        RulesFromSettings(session),
        TellAboutClaims(uow),
        uow.audit,
        uow.outbox,
        ClaimPolicy(),
        Uninvolved(partial(partners.is_own, session)),
    )


def claim_queries(
    session: Session, partners: ClaimPartners, names_of: NamesOf, now: datetime
) -> ClaimQueries:
    lost_after = SqlSettingValues(session).value(CLAIMS_LOST_AFTER_WORKING_DAYS, now)
    return ClaimQueries(session, ClaimPolicy(), names_of, partners.shown(session), lost_after, now)


def show_claim(
    uow: UnitOfWork, partners: ClaimPartners, names_of: NamesOf, claim_id: UUID
) -> WholeClaim:
    """What people told us is read only with a record of who did."""
    queries = claim_queries(uow.session, partners, names_of, uow.context.now())
    found = queries.whole(uow.context.actor, claim_id)
    uow.audit.record(AuditRecord("claim.read", Subject("claim", claim_id), {}))
    return found


def payable_now(session: Session, partners: ClaimPartners, claim_id: UUID) -> Payable | None:
    parcel_id = parcel_of_claim(session, claim_id)
    if parcel_id is None:
        return None
    in_doubt = partners.shown(session).is_in_doubt(parcel_id)
    return payable(session, claim_id, is_in_doubt=in_doubt)


def _close_those_found(partners: ClaimPartners, transactions: Transactions, clock: Clock) -> int:
    done, after = 0, None
    while True:
        with transactions.begin(job_context(clock)) as uow:
            waiting = SqlClaims(uow.session).undecided_by_system(after, AT_ONCE)
        for claim_id in waiting:
            with transactions.begin(job_context(clock)) as uow:
                done += claim_commands(uow, partners).close_if_found(claim_id)
        if len(waiting) < AT_ONCE:
            return done
        after = waiting[-1]


def _look_at_those_seen(partners: ClaimPartners, transactions: Transactions, clock: Clock) -> int:
    done, after = 0, None
    while True:
        with transactions.begin(job_context(clock)) as uow:
            seen = partners.parcels(uow).seen_again(after, AT_ONCE)
        for parcel_id, at in seen:
            with transactions.begin(job_context(clock)) as uow:
                done += claim_commands(uow, partners).seen_again(parcel_id, at)
        if len(seen) < AT_ONCE:
            return done
        after = seen[-1][0]


def _open_for_missing(partners: ClaimPartners, transactions: Transactions, clock: Clock) -> int:
    done, after = 0, None
    while True:
        with transactions.begin(job_context(clock)) as uow:
            before = clock.now() - RulesFromSettings(uow.session).missing_after(clock.now())
            missing = partners.parcels(uow).without_record_since(before, after, AT_ONCE)
            held = partners.on_hold(uow.session, missing)
        for parcel_id in missing:
            if parcel_id not in held:
                with transactions.begin(job_context(clock)) as uow:
                    done += claim_commands(uow, partners).tell_missing(parcel_id)
        if len(missing) < AT_ONCE:
            return done
        after = missing[-1]


def claim_jobs(partners: ClaimPartners) -> list[Job]:
    def look_for_missing(transactions: Transactions, clock: Clock) -> int:
        found = _close_those_found(partners, transactions, clock)
        found += _look_at_those_seen(partners, transactions, clock)
        return found + _open_for_missing(partners, transactions, clock)

    def chase(transactions: Transactions, clock: Clock) -> int:
        with transactions.begin(job_context(clock)) as uow:
            claims, tellers = SqlClaims(uow.session), TellAboutClaims(uow)
            return ChasingClaims(uow.context, claims, tellers).run(AT_ONCE)

    return [Job("claims.look_for_missing", look_for_missing), Job("claims.chase", chase)]
