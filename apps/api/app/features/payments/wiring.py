import logging
import secrets
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from ipaddress import IPv4Network, IPv6Network, ip_address
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.payments.adapters.chosen import NoMoneyCanComeError, provider_from
from app.features.payments.adapters.storage import (
    FeesOfParcels,
    SqlBills,
    SqlCases,
    SqlPayments,
    SqlReceivedMoney,
    SqlSweeps,
    TimesFromSettings,
)
from app.features.payments.commands.asking import AskForFees, AskingForFees
from app.features.payments.commands.checking import Checking
from app.features.payments.commands.finance import FinanceDesk
from app.features.payments.commands.hearing import Hearing
from app.features.payments.commands.prompting import Prompting
from app.features.payments.commands.settling import Settling
from app.features.payments.commands.sweeping import Sweeping
from app.features.payments.commands.throttle import PromptThrottle
from app.features.payments.commands.unneeded import Unneeded
from app.features.payments.domain.provider import ProviderEvent, StatusAnswer
from app.features.payments.events import QUERY_DUE, SWEEP_DUE
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import (
    CarriageTerms,
    ListUnavailable,
    PaymentProvider,
    Transfer,
    UnreadableReport,
)
from app.features.payments.queries import (
    FeeQueries,
    FinanceQueries,
    ReceivedCard,
    paid_for,
    unasked_payments,
    waiting_payments,
)
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.consumers import Work
from app.shared.jobs import Job, job_context
from app.shared.limits import RateLimiter
from app.shared.logs import log_event
from app.shared.network import ClientAddress
from app.shared.pagination import Page, PageRequest
from app.shared.ports import AuditRecord, Subject
from app.shared.settings import PaymentSettings
from app.shared.standing import IsOwn
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork

__all__ = [
    "AskForFees",
    "NoMoneyCanComeError",
    "PaymentDesk",
    "PaymentProvider",
    "UnreadableReport",
    "paid_for",
    "provider_from",
]

logger = logging.getLogger(__name__)
AT_ONCE = 200


@dataclass(frozen=True)
class PaymentDesk:
    """What the web server needs. It sends no prompt itself: the worker does."""

    provider: PaymentProvider | None
    report_secret: str | None
    reports_from: Sequence[IPv4Network | IPv6Network]
    paybill: str | None
    carriage_terms: CarriageTerms

    def may_report(self, address: ClientAddress) -> bool:
        if not self.reports_from:
            return True
        return address.value is not None and any(
            ip_address(address.value) in network for network in self.reports_from
        )


def desk_from(settings: PaymentSettings, clock: Clock, terms: CarriageTerms) -> PaymentDesk:
    """Phones and shops need the web server when nobody can pay. So it starts without a provider,
    and says so in its log. The worker does not start."""
    try:
        provider = provider_from(settings, clock)
    except NoMoneyCanComeError as missing:
        log_event(logger, logging.ERROR, "payments.nobody_can_pay", failure=missing)
        provider = None
    secret = settings.payment_report_secret
    return PaymentDesk(
        provider,
        secret.get_secret_value() if secret else None,
        settings.payment_reports_from,
        settings.mpesa_shortcode,
        terms,
    )


def _payments(uow: UnitOfWork) -> SqlPayments:
    return SqlPayments(uow.session, uow.context.now())


def _bills(uow: UnitOfWork) -> SqlBills:
    return SqlBills(uow.session, uow.context.now())


def _settling(uow: UnitOfWork, payments: SqlPayments, bills: SqlBills) -> Settling:
    return Settling(uow.context, bills, payments, SqlCases(uow.session), uow.outbox, uow.audit)


def asking_for_fees(
    uow: UnitOfWork, provider: PaymentProvider, terms: CarriageTerms
) -> AskingForFees:
    return AskingForFees(
        uow.context,
        PaymentPolicy(),
        FeesOfParcels(uow.session, terms, uow.context.now()),
        _bills(uow),
        _payments(uow),
        uow.outbox,
        uow.audit,
        provider.name,
        secrets.randbelow,
    )


def prompt_throttle(limiter: RateLimiter) -> PromptThrottle:
    return PromptThrottle(limiter)


def _hearing(uow: UnitOfWork) -> Hearing:
    payments, bills = _payments(uow), _bills(uow)
    received = SqlReceivedMoney(uow.session, uow.context.now())
    return Hearing(uow.context, _settling(uow, payments, bills), bills, payments, received)


def hear_prompt(uow: UnitOfWork, event: ProviderEvent) -> bool:
    return _hearing(uow).prompt_answered(event)


def hear_transfer(uow: UnitOfWork, transfer: Transfer) -> bool:
    return _hearing(uow).transfer_came(transfer)


def _prompting(uow: UnitOfWork) -> Prompting:
    payments = _payments(uow)
    return Prompting(uow.context, _settling(uow, payments, _bills(uow)), payments)


def _checking(uow: UnitOfWork) -> Checking:
    payments = _payments(uow)
    rules = TimesFromSettings(SqlSettingValues(uow.session))
    return Checking(uow.context, _settling(uow, payments, _bills(uow)), payments, rules)


def send_prompt(work: Work, provider: PaymentProvider, payment_id: UUID) -> None:
    """No transaction is open while the provider is called."""
    with work.unit_of_work() as uow:
        request = _prompting(uow).begin(payment_id)
    if request is None:
        return
    reply = provider.request_prompt(request)
    with work.unit_of_work() as uow:
        _prompting(uow).finish(payment_id, reply)
    log_event(
        logger,
        logging.INFO,
        "payment.prompted",
        payment_id=str(payment_id),
        reply=type(reply).__name__,
        because=getattr(reply, "because", None),
    )


def ask_provider(work: Work, provider: PaymentProvider, payment_id: UUID) -> None:
    with work.unit_of_work() as uow:
        query = _checking(uow).begin(payment_id)
    if query is None:
        return
    answer = provider.query_status(query)
    if not isinstance(answer, StatusAnswer):
        return
    with work.unit_of_work() as uow:
        _checking(uow).finish(answer)
    log_event(
        logger,
        logging.INFO,
        "payment.asked_about",
        payment_id=str(payment_id),
        verdict=answer.verdict.value,
        because=answer.because.value if answer.because else None,
    )


def finance_desk(uow: UnitOfWork, is_own: IsOwn) -> FinanceDesk:
    payments = _payments(uow)
    return FinanceDesk(
        uow.context,
        PaymentPolicy(),
        _settling(uow, payments, _bills(uow)),
        payments,
        SqlReceivedMoney(uow.session, uow.context.now()),
        SqlCases(uow.session),
        uow.audit,
        Uninvolved(partial(is_own, uow.session)),
    )


def _sweeping(uow: UnitOfWork) -> Sweeping:
    received = SqlReceivedMoney(uow.session, uow.context.now())
    return Sweeping(uow.context, SqlSweeps(uow.session), received, _hearing(uow), _checking(uow))


def sweep_list(work: Work, provider: PaymentProvider, sweep_id: UUID, since: datetime) -> None:
    """Fetches the list and writes it down. What each line belongs to is found out afterwards, so
    that a long list does not hold up the lane."""
    try:
        lines = provider.received_since(since)
    except ListUnavailable:
        with work.unit_of_work() as uow:
            _sweeping(uow).fail(sweep_id)
        log_event(logger, logging.WARNING, "payments.list_unavailable")
        return
    with work.unit_of_work() as uow:
        new = _sweeping(uow).take(sweep_id, lines)
    log_event(logger, logging.INFO, "payments.swept", lines=len(lines), new=new)


def start_sweep(provider: Callable[[], PaymentProvider]) -> Job:
    def run(transactions: Transactions, clock: Clock) -> int:
        with transactions.begin(job_context(clock)) as uow:
            begun = _sweeping(uow).begin(provider().name, uow.outbox, SWEEP_DUE)
        return begun is not None

    return Job("payments.start_sweep", run)


def place_received(transactions: Transactions, clock: Clock) -> int:
    """One transaction for each, so that one that fails stops no other."""
    with transactions.sessions() as session:
        waiting = SqlReceivedMoney(session, clock.now()).to_place(AT_ONCE)
    placed = 0
    for received_id in waiting:
        with transactions.begin(job_context(clock)) as uow:
            placed += _sweeping(uow).place(received_id)
    return placed


PLACE_RECEIVED = Job("payments.place_received", place_received)
ConfirmFee = Callable[[UnitOfWork, UUID, UUID], bool]
"""Lets a parcel travel. False when it was cancelled by then."""


def fee_settled(uow: UnitOfWork, parcel_id: UUID, payment_id: UUID, confirm: ConfirmFee) -> None:
    if not confirm(uow, parcel_id, payment_id):
        Unneeded(uow.context, SqlCases(uow.session), uow.audit).note(payment_id, parcel_id)


def fee_queries(session: Session, desk: PaymentDesk) -> FeeQueries:
    return FeeQueries(session, PaymentPolicy(), desk.paybill)


def finance_queries(session: Session, now: datetime) -> FinanceQueries:
    return FinanceQueries(session, PaymentPolicy(), now)


def show_nobodys_money(uow: UnitOfWork, paging: PageRequest) -> Page[ReceivedCard]:
    """What people typed can be their own number or name, so whoever reads it leaves a record."""
    actor = uow.context.actor
    page = finance_queries(uow.session, uow.context.now()).nobodys(actor, paging)
    if page.items and actor.id is not None:
        facts = {"records": [str(item.id) for item in page.items]}
        uow.audit.record(AuditRecord("received_money.listed", Subject("user", actor.id), facts))
    return page


def watch_payments(transactions: Transactions, clock: Clock) -> int:
    """Ends the waiting for those that nobody told us of, and asks again where a question was
    lost."""
    now: datetime = clock.now()
    with transactions.sessions() as session:
        times = TimesFromSettings(SqlSettingValues(session)).at(now)
        waiting = waiting_payments(
            session, now - times.callback_wait, now - times.unknown_deadline, AT_ONCE
        )
        unasked = unasked_payments(session, now, times.budget.max_per_payment, AT_ONCE)
    changed = 0
    for payment_id in waiting:
        with transactions.begin(job_context(clock)) as uow:
            changed += _checking(uow).watch(payment_id)
    for payment_id in set(unasked) - set(waiting):
        with transactions.begin(job_context(clock)) as uow:
            uow.outbox.enqueue(QUERY_DUE, {}, subject=Subject("payment", payment_id))
    return changed


WATCH_PAYMENTS = Job("payments.watch", watch_payments)
