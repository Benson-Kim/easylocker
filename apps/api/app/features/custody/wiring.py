import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.custody.adapters import (
    RulesFromSettings,
    SqlChain,
    SqlCorrections,
    SqlEventLog,
    SqlExceptions,
    SqlOutcomes,
    forget_positions,
)
from app.features.custody.commands.alerts import Alerts
from app.features.custody.commands.applier import Applier, Tools
from app.features.custody.commands.correcting import Correcting
from app.features.custody.commands.intake import Placed, ReceiveBatch
from app.features.custody.commands.movements import Movements
from app.features.custody.commands.objecting import Objecting
from app.features.custody.commands.reviewers import ReviewersWhoLeft
from app.features.custody.commands.support import RefusalDenials, SupportCommands
from app.features.custody.domain.exception import CustodyException, ExceptionKind
from app.features.custody.domain.log import Entry
from app.features.custody.policy import CustodyPolicy
from app.features.custody.ports import (
    Answering,
    ApplyFaultError,
    Compartments,
    CustodyRules,
    Faults,
    Grants,
    HolderNames,
    HoldsOnParcels,
    KnownHolders,
    PaperCodes,
    Parcels,
    RulesInForce,
    ToCall,
    TwoPeople,
    Watched,
    WatchedPeople,
)
from app.features.custody.queries import (
    AskedAgain,
    ExceptionQueries,
    LaterResult,
    PutDowns,
    SyncQueries,
    open_tasks_about_parcels,
    open_tasks_about_people,
    parcels_to_recheck,
    put_down_to,
    unconfirmed_since,
)
from app.features.devices.commands import Device
from app.features.devices.queries import KnownDevices
from app.features.devices.wiring import device_logs
from app.features.settings.queries import CUSTODY_POSITION_DAYS, SqlSettingValues
from app.shared.clock import Clock
from app.shared.errors import NotFound
from app.shared.jobs import Job, job_context
from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.logs import log_event
from app.shared.pagination import PageRequest
from app.shared.ports import AuditRecord, Subject
from app.shared.standing import IsOwn
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork
from easylocker_rules import Holder

logger = logging.getLogger(__name__)

JUDGED_AT_ONCE = 500
DUE_AT_ONCE = 100
FORGOTTEN_AT_ONCE = 1_000
TOLD_AT_ONCE = 100
TOLD_WITHOUT_A_TIME = timedelta(days=30)
OVERLAP = timedelta(minutes=2)
ASKS_PER_DEVICE = Limit("custody.outcomes.device", 120, timedelta(hours=1))

InOneTransaction = Callable[[Callable[[UnitOfWork], Any]], Any]


@dataclass(frozen=True)
class CustodyPartners:
    """What other features supply. Each is made for the transaction it joins, so the parcel, the
    grant and the event commit together."""

    parcels: Callable[[UnitOfWork], Parcels]
    grants: Callable[[UnitOfWork], Grants]
    papers: Callable[[Session], PaperCodes]
    compartments: Callable[[Session], Compartments]
    two_people: Callable[[UnitOfWork], TwoPeople]
    holders: Callable[[Session, datetime], KnownHolders]
    faults: Callable[[Session], Faults]
    holds: Callable[[Session], HoldsOnParcels]
    names: Callable[[Session, datetime], HolderNames]
    watched: Callable[[Session, datetime], Watched]
    people: Callable[[UnitOfWork], WatchedPeople]
    is_own: IsOwn
    answering: Callable[[UnitOfWork], Answering]
    spoken_for: Callable[[Session, UUID], Sequence[Holder]]


@dataclass(frozen=True)
class SyncAnswer:
    acknowledged_through: int
    conflict_at: int | None
    device_status: str
    results: Sequence[Placed]


def _report_fault(event_id: UUID, fault: ApplyFaultError) -> None:
    log_event(
        logger,
        logging.ERROR,
        "custody.apply_failed",
        failure=fault,
        device_event_id=str(event_id),
    )


def _rules(uow: UnitOfWork) -> RulesFromSettings:
    return RulesFromSettings(SqlSettingValues(uow.session))


def _known_device(session: Session) -> Callable[[UUID], Device]:
    known = KnownDevices(session)
    return lambda device_id: known.find([device_id])[device_id]


def _movements(uow: UnitOfWork, partners: CustodyPartners) -> Movements:
    session = uow.session
    return Movements(
        SqlEventLog(session),
        SqlOutcomes(session),
        SqlChain(session),
        partners.grants(uow),
        partners.papers(session),
        partners.compartments(session),
        SqlExceptions(session),
        session.begin_nested,
        uow.outbox,
    )


def receive_batch(uow: UnitOfWork) -> ReceiveBatch:
    session = uow.session
    return ReceiveBatch(uow.context, device_logs(uow), SqlEventLog(session), SqlExceptions(session))


@dataclass(frozen=True)
class RulesAtStart:
    """Reads the settings once, so that one run judges all its events by the same rules."""

    rules: CustodyRules

    def at(self, moment: datetime) -> CustodyRules:
        return self.rules


def applier(
    uow: UnitOfWork, partners: CustodyPartners, rules: RulesInForce | None = None
) -> Applier:
    session = uow.session
    return Applier(
        uow.context,
        Tools(
            devices=device_logs(uow),
            known_devices=_known_device(session),
            parcels=partners.parcels(uow),
            log=SqlEventLog(session),
            outcomes=SqlOutcomes(session),
            chain=SqlChain(session),
            exceptions=SqlExceptions(session),
            faults=partners.faults(session),
            holds=partners.holds(session),
            movements=_movements(uow, partners),
            corrections=SqlCorrections(session),
            rules=rules or _rules(uow),
            savepoint=session.begin_nested,
            report_fault=_report_fault,
        ),
    )


def support_commands(uow: UnitOfWork, partners: CustodyPartners) -> SupportCommands:
    session = uow.session
    return SupportCommands(
        uow.context,
        device_logs(uow),
        _known_device(session),
        partners.parcels(uow),
        SqlEventLog(session),
        SqlOutcomes(session),
        SqlChain(session),
        SqlExceptions(session),
        _movements(uow, partners),
        applier(uow, partners),
        _rules(uow),
        partners.two_people(uow),
        uow.audit,
        CustodyPolicy(),
        Uninvolved(partial(partners.is_own, session)),
        partners.answering(uow),
        SqlCorrections(session),
        refusal_denials(uow, partners),
    )


def correcting(uow: UnitOfWork, partners: CustodyPartners) -> Correcting:
    session = uow.session
    return Correcting(
        uow.context,
        partners.parcels(uow),
        SqlOutcomes(session),
        SqlChain(session),
        SqlCorrections(session),
        partners.holders(session, uow.context.now()),
        partners.two_people(uow),
        applier(uow, partners),
        session.begin_nested,
        uow.audit,
        CustodyPolicy(),
        Uninvolved(partial(partners.is_own, session)),
        partners.answering(uow),
    )


def objecting(uow: UnitOfWork, partners: CustodyPartners) -> Objecting:
    session = uow.session
    return Objecting(
        uow.context,
        SqlCorrections(session),
        SqlExceptions(session),
        partners.answering(uow),
        _rules(uow),
        uow.audit,
    )


def put_down_to_me(
    session: Session, partners: CustodyPartners, person_id: UUID, request: PageRequest
) -> PutDowns:
    return put_down_to(session, partners.spoken_for(session, person_id), request)


def reviewers_who_left(uow: UnitOfWork) -> ReviewersWhoLeft:
    return ReviewersWhoLeft(uow.context, SqlExceptions(uow.session), uow.audit)


def alerts(uow: UnitOfWork, partners: CustodyPartners) -> Alerts:
    session = uow.session
    return Alerts(
        uow.context,
        device_logs(uow),
        SqlEventLog(session),
        SqlOutcomes(session),
        SqlExceptions(session),
        partners.grants(uow),
        partners.watched(session, uow.context.now()),
        partners.people(uow),
        _rules(uow),
    )


def ask_about_a_refusal(uow: UnitOfWork, parcel_id: UUID) -> None:
    """The recipient could not be told of it. The caller holds the parcel."""
    now, kind = uow.context.now(), ExceptionKind.REFUSAL_IN_DOUBT
    exceptions = SqlExceptions(uow.session)
    if exceptions.open_about_parcel(parcel_id, kind) is None:
        due_at = now + _rules(uow).at(now).decide_within
        exceptions.add(
            CustodyException.open(kind, now, parcel_id=parcel_id, detail="NOT_TOLD", due_at=due_at)
        )


def refusal_denials(uow: UnitOfWork, partners: CustodyPartners) -> RefusalDenials:
    return RefusalDenials(
        partners.parcels(uow), SqlOutcomes(uow.session), alerts(uow, partners), uow.audit
    )


def whom_to_call(
    uow: UnitOfWork, partners: CustodyPartners, exception_id: UUID
) -> Sequence[ToCall]:
    """Private numbers, so it is written down who saw them, and only while the rider is missed."""
    CustodyPolicy().resolve_exceptions(uow.context.actor)
    found = SqlExceptions(uow.session).lock(exception_id)
    is_open = found is not None and found.resolved_at is None
    if found is None or not is_open or found.kind is not ExceptionKind.RIDER_SILENT:
        raise NotFound("There is nobody to call for this.")
    if found.person_id is None:
        raise NotFound("There is nobody to call for this.")
    subject = Subject("custody_exception", exception_id)
    uow.audit.record(AuditRecord("custody_exception.numbers_shown", subject, {}))
    return partners.people(uow).to_call(found.person_id)


def exception_queries(
    session: Session, partners: CustodyPartners, now: datetime
) -> ExceptionQueries:
    return ExceptionQueries(
        session, CustodyPolicy(), partners.names(session, now), partners.holders(session, now)
    )


def sync(
    in_one: InOneTransaction,
    partners: CustodyPartners,
    device_id: UUID,
    entries: Sequence[Entry],
) -> SyncAnswer:
    """Stores the batch in one transaction, then judges each event in its own. Every step may stop
    halfway: what is stored stays stored, and a resend or the job goes on from there."""
    placed: list[Placed] = in_one(lambda uow: receive_batch(uow).run(device_id, entries))
    judge_waiting(in_one, partners, device_id)
    return in_one(lambda uow: _answer(uow, device_id, placed))  # type: ignore[no-any-return]


@dataclass(frozen=True)
class LaterAnswer:
    through: datetime
    results: Sequence[LaterResult]
    next_after: int | None


def what_became(
    uow: UnitOfWork,
    limiter: RateLimiter,
    device_id: UUID,
    log_of: UUID,
    since: datetime | None,
    after: int,
) -> LaterAnswer:
    """The answer reaches back a little before `since`, because what one request wrote may show up
    after another one has already read a later time."""
    count_attempt(limiter, ASKS_PER_DEVICE, str(device_id))
    known, now = KnownDevices(uow.session), uow.context.now()
    if log_of != device_id and not known.took_the_place_of(device_id, log_of):
        raise NotFound("This phone did not take the place of that one.", code="not_your_log")
    device = known.find([log_of])[log_of]
    asked = AskedAgain((since or now - TOLD_WITHOUT_A_TIME) - OVERLAP, after, TOLD_AT_ONCE + 1)
    found = SyncQueries(uow.session).changed(log_of, _holder(device), asked)
    page = found[:TOLD_AT_ONCE]
    more = len(found) > TOLD_AT_ONCE
    return LaterAnswer(now, page, page[-1].sequence if more else None)


def _holder(device: Device) -> Holder:
    owner = device.owner
    if owner.user_id is not None:
        return Holder("RIDER", str(owner.user_id))
    return Holder("LOCATION", str(owner.location_id))


def _answer(uow: UnitOfWork, device_id: UUID, placed: Sequence[Placed]) -> SyncAnswer:
    device = KnownDevices(uow.session).find([device_id])[device_id]
    fresh = [item.number for item in placed if item.outcome is None and item.number]
    became = SyncQueries(uow.session).results(device_id, fresh)
    results = [
        item
        if item.outcome is not None or item.number is None
        else Placed(item.number, became[item.number].outcome, became[item.number].reason)
        for item in placed
    ]
    clashes = [item.number for item in placed if item.clashes and item.number]
    return SyncAnswer(
        device.log.acknowledged_through,
        min(clashes, default=None),
        device.status.value.upper(),
        results,
    )


def judge_waiting(in_one: InOneTransaction, partners: CustodyPartners, device_id: UUID) -> int:
    """A fault of ours stops this device's log here, says so, and is tried again by the job."""
    rules = RulesAtStart(in_one(lambda uow: _rules(uow).at(uow.context.now())))
    for judged in range(JUDGED_AT_ONCE):
        try:
            if not in_one(lambda uow: applier(uow, partners, rules).judge_next(device_id)):
                return judged
        except ApplyFaultError as fault:
            log_event(
                logger,
                logging.ERROR,
                "custody.log_stopped",
                failure=fault,
                device_id=str(device_id),
            )
            return judged
    return JUDGED_AT_ONCE


def _tasks_about_people(uow: UnitOfWork) -> list[UUID]:
    found: list[UUID] = []
    while page := open_tasks_about_people(uow.session, found[-1] if found else None, DUE_AT_ONCE):
        found += page
    return found


def _look_at_person(partners: CustodyPartners, exception_id: UUID, uow: UnitOfWork) -> int:
    return alerts(uow, partners).look_at_person(exception_id)


def _miss(partners: CustodyPartners, person_id: UUID, uow: UnitOfWork) -> int:
    return alerts(uow, partners).rider_silent(person_id)


def custody_jobs(partners: CustodyPartners) -> list[Job]:

    def judge(transactions: Transactions, clock: Clock) -> int:
        in_one = _as_job(transactions, clock)
        devices = _each_device(transactions, KnownDevices.with_unjudged_events)
        return sum(judge_waiting(in_one, partners, device_id) for device_id in devices)

    def recheck(transactions: Transactions, clock: Clock) -> int:
        def due(uow: UnitOfWork) -> list[UUID]:
            window = _rules(uow).at(clock.now()).rule.pending_window_ms
            ended = clock.now() - timedelta(milliseconds=window)
            return parcels_to_recheck(uow.session, ended, DUE_AT_ONCE)

        def one(uow: UnitOfWork, parcel_id: UUID) -> int:
            return applier(uow, partners).recheck(parcel_id)

        return _each(_as_job(transactions, clock), due, one)

    def alert_gaps(transactions: Transactions, clock: Clock) -> int:
        def waiting(uow: UnitOfWork) -> list[UUID]:
            return _each_device(transactions, KnownDevices.waiting_behind_a_gap)

        def one(uow: UnitOfWork, device_id: UUID) -> int:
            return alerts(uow, partners).gap(device_id)

        return _each(_as_job(transactions, clock), waiting, one)

    def alert_unconfirmed(transactions: Transactions, clock: Clock) -> int:
        def due(uow: UnitOfWork) -> list[UUID]:
            before = clock.now() - _rules(uow).at(clock.now()).unconfirmed_alert
            return unconfirmed_since(uow.session, before, DUE_AT_ONCE)

        def one(uow: UnitOfWork, event_id: UUID) -> int:
            return alerts(uow, partners).unconfirmed(event_id)

        return _each(_as_job(transactions, clock), due, one)

    def watch(transactions: Transactions, clock: Clock) -> int:
        """First ends the tasks that are over, then raises those of parcels that stand still."""
        in_one = _as_job(transactions, clock)
        settled, after = 0, None
        with transactions.sessions() as session:
            open_now: list[UUID] = []
            while page := open_tasks_about_parcels(session, after, DUE_AT_ONCE):
                open_now += page
                after = page[-1]
            still = list(partners.watched(session, clock.now()).standing_still())
        for exception_id in open_now:
            settled += in_one(partial(_settle, partners, exception_id))
        for exception_id in in_one(_tasks_about_people):
            settled += in_one(partial(_look_at_person, partners, exception_id))
        for person_id in in_one(lambda uow: list(partners.people(uow).silent())):
            settled += in_one(partial(_miss, partners, person_id))
        for parcel_id, status in still:
            settled += in_one(partial(_raise, partners, parcel_id, status))
        return settled

    def forget(transactions: Transactions, clock: Clock) -> int:
        in_one, forgotten = _as_job(transactions, clock), 0
        while gone := in_one(partial(_forget_some, clock.now())):
            forgotten += gone
        return forgotten

    return [
        Job("custody.judge_waiting", judge),
        Job("custody.recheck_pending", recheck),
        Job("custody.alert_gaps", alert_gaps),
        Job("custody.alert_unconfirmed", alert_unconfirmed),
        Job("custody.watch_parcels", watch),
        Job("custody.forget_positions", forget),
    ]


def _forget_some(now: datetime, uow: UnitOfWork) -> int:
    days = SqlSettingValues(uow.session).value(CUSTODY_POSITION_DAYS, now)
    return forget_positions(uow.session, now - timedelta(days=days), FORGOTTEN_AT_ONCE)


def _settle(partners: CustodyPartners, exception_id: UUID, uow: UnitOfWork) -> int:
    return alerts(uow, partners).settle_if_over(exception_id)


def _raise(partners: CustodyPartners, parcel_id: UUID, status: str, uow: UnitOfWork) -> int:
    return alerts(uow, partners).standing_still(parcel_id, status)


def _as_job(transactions: Transactions, clock: Clock) -> InOneTransaction:
    def run(work: Callable[[UnitOfWork], Any]) -> Any:
        with transactions.begin(job_context(clock)) as uow:
            return work(uow)

    return run


def _each(
    in_one: InOneTransaction,
    due: Callable[[UnitOfWork], list[UUID]],
    work: Callable[[UnitOfWork, UUID], int],
) -> int:
    """One transaction for each record, so that one of them cannot undo the others."""
    changed = 0
    for record_id in in_one(due):
        changed += in_one(partial(_call, work, record_id))
    return changed


def _call(work: Callable[[UnitOfWork, UUID], int], record_id: UUID, uow: UnitOfWork) -> int:
    return work(uow, record_id)


def _each_device(
    transactions: Transactions, page: Callable[[KnownDevices, UUID | None, int], list[UUID]]
) -> list[UUID]:
    found: list[UUID] = []
    after: UUID | None = None
    with transactions.sessions() as session:
        while ids := page(KnownDevices(session), after, DUE_AT_ONCE):
            found += ids
            after = ids[-1]
    return found
