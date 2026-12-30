from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.adapters import (
    ApprovedByTwo,
    BookedParcels,
    GrantKeys,
    PlatformSigner,
    RandomCodes,
    RulesFromSettings,
    SqlAccessGrants,
    SqlGrantBatches,
    SqlRejections,
)
from app.features.access_grants.commands.delivering import Delivering
from app.features.access_grants.commands.expiring import Expiring
from app.features.access_grants.commands.issuing import Issuing
from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.on_devices import DeviceBatches, GrantsForCustody
from app.features.access_grants.commands.redeeming import Redeeming
from app.features.access_grants.commands.sending import Sending
from app.features.access_grants.commands.throttle import SendingThrottle
from app.features.access_grants.policy import AccessGrantPolicy
from app.features.access_grants.ports import CodeGenerator, DeviceKeys
from app.features.access_grants.queries import AccessGrantQueries, GrantStanding
from app.features.approvals.wiring import approvals_in_use
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.errors import NotFound
from app.shared.jobs import Job, job_context
from app.shared.limits import RateLimiter
from app.shared.pagination import Page, PageRequest
from app.shared.ports import AuditRecord, Subject
from app.shared.uow import Transactions, UnitOfWork

__all__ = ["AccessGrantTools", "GrantKeys", "PlatformSigner"]

EXPIRED_AT_ONCE = 500


@dataclass(frozen=True)
class AccessGrantTools:
    """What does not change between requests."""

    keys: GrantKeys
    codes: CodeGenerator = field(default_factory=RandomCodes)


def _grants(uow: UnitOfWork) -> SqlAccessGrants:
    return SqlAccessGrants(uow.session, uow.context.now())


def _rules(uow: UnitOfWork) -> RulesFromSettings:
    return RulesFromSettings(SqlSettingValues(uow.session))


def _journal(uow: UnitOfWork) -> GrantJournal:
    return GrantJournal(_grants(uow), uow.audit, uow.outbox)


def issuing(uow: UnitOfWork, tools: AccessGrantTools) -> Issuing:
    return Issuing(
        uow.context,
        BookedParcels(uow),
        _grants(uow),
        _rules(uow),
        tools.keys,
        tools.keys,
        tools.codes,
        _journal(uow),
    )


def sending(uow: UnitOfWork, tools: AccessGrantTools, limiter: RateLimiter) -> Sending:
    return Sending(
        uow.context,
        AccessGrantPolicy(),
        BookedParcels(uow),
        _grants(uow),
        issuing(uow, tools),
        _journal(uow),
        SendingThrottle(limiter),
        _rules(uow),
        ApprovedByTwo(approvals_in_use(uow)),
    )


def redeeming(uow: UnitOfWork, tools: AccessGrantTools) -> Redeeming:
    """For a desk, a field phone or a locker that is online."""
    return Redeeming(
        uow.context,
        _grants(uow),
        SqlRejections(uow.session),
        _rules(uow),
        tools.keys,
        _journal(uow),
    )


def device_batches(
    uow: UnitOfWork, tools: AccessGrantTools, devices: DeviceKeys, signer: PlatformSigner
) -> DeviceBatches:
    return DeviceBatches(
        uow.context,
        _grants(uow),
        SqlGrantBatches(uow.session),
        devices,
        tools.keys,
        signer,
        _journal(uow),
        uow.audit,
    )


def grants_for_custody(uow: UnitOfWork, tools: AccessGrantTools) -> GrantsForCustody:
    """The `Grants` port of the custody applier."""
    return GrantsForCustody(
        uow.context,
        _grants(uow),
        SqlRejections(uow.session),
        _rules(uow),
        _journal(uow),
        issuing(uow, tools),
    )


def delivering(uow: UnitOfWork, tools: AccessGrantTools) -> Delivering:
    return Delivering(uow.context, _grants(uow), tools.keys, _journal(uow))


def standing(session: Session, grant_id: UUID, now: datetime) -> GrantStanding:
    """For someone who was just allowed to act on this grant."""
    found = AccessGrantQueries(session).one(grant_id, now)
    if found is None:
        raise NotFound("There is no such code.")
    return found


def show_grants(uow: UnitOfWork, parcel_id: UUID, paging: PageRequest) -> Page[GrantStanding]:
    """For staff. The record of who looked commits before the page is sent."""
    scope = AccessGrantPolicy().manage(uow.context.actor)
    if not BookedParcels(uow).is_owned(scope, parcel_id):
        raise NotFound("Parcel not found.")
    page = AccessGrantQueries(uow.session).of_parcel(parcel_id, paging, uow.context.now())
    uow.audit.record(
        AuditRecord(
            "access_grants.listed", Subject("parcel", parcel_id), {"shown": len(page.items)}
        )
    )
    return page


def expire_overdue(transactions: Transactions, clock: Clock) -> int:
    """One transaction for each grant. Two workers may run it at once: the second finds nothing
    left to close."""
    with transactions.sessions() as session:
        due = SqlAccessGrants(session, clock.now()).overdue(clock.now(), EXPIRED_AT_ONCE)
    closed = 0
    for grant_id in due:
        with transactions.begin(job_context(clock)) as uow:
            closed += Expiring(uow.context, _grants(uow), _journal(uow)).expire(grant_id)
    return closed


EXPIRE_OVERDUE = Job("access_grants.expire", expire_overdue)
