from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from functools import partial
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.adapters import (
    ApprovedByTwo,
    BookedParcels,
    GrantKeys,
    ParcelsOfHolder,
    PlatformSigner,
    RandomCodes,
    RulesFromSettings,
    SqlAccessGrants,
    SqlGrantBatches,
    SqlRejections,
)
from app.features.access_grants.commands.asking_again import AskingAgain
from app.features.access_grants.commands.delivering import Delivering
from app.features.access_grants.commands.expiring import Expiring
from app.features.access_grants.commands.handing_on import HandingOn
from app.features.access_grants.commands.issuing import Issuing
from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.on_devices import (
    BATCHES_AT_ONCE,
    DeviceBatches,
    GrantsForCustody,
)
from app.features.access_grants.commands.redeeming import Redeeming
from app.features.access_grants.commands.sending import Sending
from app.features.access_grants.commands.supplying import Supplying, stopped_with
from app.features.access_grants.commands.throttle import SendingThrottle
from app.features.access_grants.policy import AccessGrantPolicy
from app.features.access_grants.ports import (
    AnsweredPayments,
    CodeGenerator,
    Colleagues,
    DeviceKeys,
    DeviceRegister,
    StoppedParcels,
    StoredBatch,
)
from app.features.access_grants.queries import AccessGrantQueries, GrantStanding
from app.features.approvals.wiring import approvals_in_use
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.errors import NotFound
from app.shared.jobs import Job, job_context
from app.shared.limits import RateLimiter
from app.shared.pagination import Page, PageRequest
from app.shared.ports import AuditRecord, Subject
from app.shared.request_context import Actor
from app.shared.standing import IsOwn, StillHold, everybodys_own, nobody_known
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork

__all__ = ["AccessGrantTools", "GrantKeys", "PlatformSigner", "SupplyPartners"]

ACTIVE, SUSPENDED = "active", "suspended"
InOneTransaction = Callable[[Callable[[UnitOfWork], Any]], Any]

EXPIRED_AT_ONCE = 500


@dataclass(frozen=True)
class AccessGrantTools:
    """What does not change between requests."""

    keys: GrantKeys
    codes: CodeGenerator = field(default_factory=RandomCodes)
    still_hold: StillHold = nobody_known
    is_own: IsOwn = everybodys_own


@dataclass(frozen=True)
class SupplyPartners:
    """What sending codes to devices needs from other features, and the key that signs. sender
    proves who asks, from the request as it was sent and its signature."""

    sender: Callable[[Session, UUID, bytes, str], Actor | None]
    register: Callable[[UnitOfWork], DeviceRegister]
    payments: Callable[[Session], AnsweredPayments]
    signer: PlatformSigner
    asks_to_hand_on: Callable[[Session, UUID, bytes, str], Actor | None]
    colleagues: Callable[[Session], Colleagues]
    stopped: Callable[[Session], StoppedParcels]


@dataclass(frozen=True)
class DeviceSupply:
    """`tracking_numbers` are those of the parcels that the messages arm a code for. `must_stay`
    has the number of each parcel with this holder that may go nowhere now."""

    device_status: str
    batches: Sequence[StoredBatch]
    tracking_numbers: Mapping[UUID, str]
    sealed_goods: Mapping[UUID, str]
    must_stay: Mapping[UUID, str]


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
        ApprovedByTwo(approvals_in_use(uow, tools.still_hold)),
        Uninvolved(partial(tools.is_own, uow.session)),
    )


def asking_again(uow: UnitOfWork, tools: AccessGrantTools) -> AskingAgain:
    return AskingAgain(
        uow.context, BookedParcels(uow), _grants(uow), issuing(uow, tools), _journal(uow)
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


def supply(
    in_one: InOneTransaction,
    tools: AccessGrantTools,
    partners: SupplyPartners,
    device_id: UUID,
    held_through: int,
) -> DeviceSupply:
    """The device says which message it has, and gets what comes after it. Each message is made
    in a transaction of its own, which locks the grants of that message in one order. A phone that
    is paused gets no codes, and still hears which of its parcels must stay."""

    def batches(uow: UnitOfWork) -> DeviceBatches:
        return device_batches(uow, tools, partners.register(uow), partners.signer)

    def next_batch(uow: UnitOfWork) -> bool:
        return Supplying(
            partners.register(uow),
            ParcelsOfHolder(uow),
            partners.payments(uow.session),
            _grants(uow),
            batches(uow),
        ).next_batch(device_id)

    def answer(uow: UnitOfWork) -> DeviceSupply:
        waiting = batches(uow).waiting(device_id, held_through)
        armed = {record.grant.scope.parcel_id for item in waiting for record in item.batch.arm}
        parcels = ParcelsOfHolder(uow)
        return DeviceSupply(
            ACTIVE,
            waiting,
            parcels.tracking_numbers(armed),
            parcels.sealed_goods(armed),
            must_stay(uow),
        )

    def must_stay(uow: UnitOfWork) -> Mapping[UUID, str]:
        holder = partners.register(uow).standing_of(device_id).speaks_for
        return stopped_with(holder, ParcelsOfHolder(uow), partners.stopped(uow.session))

    status = in_one(lambda uow: partners.register(uow).standing_of(device_id).status)
    if status != ACTIVE:
        stays = in_one(must_stay) if status == SUSPENDED else {}
        return DeviceSupply(status, (), {}, {}, stays)
    in_one(lambda uow: batches(uow).acknowledge(device_id, held_through))
    for _ in range(BATCHES_AT_ONCE):
        if not in_one(next_batch):
            break
    return in_one(answer)  # type: ignore[no-any-return]


def hand_on(
    uow: UnitOfWork,
    tools: AccessGrantTools,
    partners: SupplyPartners,
    device_id: UUID,
    phone: str,
    parcel_ids: Collection[UUID],
) -> str:
    """The name of the colleague who was asked."""
    colleagues = partners.colleagues(uow.session)
    giver = colleagues.giver(device_id)
    colleague = colleagues.find(device_id, phone) if giver else None
    if giver is None or colleague is None:
        raise NotFound("No colleague of yours has this number.", code="not_a_colleague")
    HandingOn(BookedParcels(uow), issuing(uow, tools), tools.codes).ask(
        giver, colleague, parcel_ids
    )
    return colleague.name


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
