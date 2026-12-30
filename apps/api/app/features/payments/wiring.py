import logging
import secrets
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from functools import partial
from ipaddress import IPv4Network, IPv6Network, ip_address
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.payments.adapters.chosen import NoMoneyCanComeError, provider_from
from app.features.payments.adapters.matches import SqlMatches
from app.features.payments.adapters.payouts import (
    PayoutRulesFromSettings,
    SqlPayoutNumbers,
    SqlPayoutOrders,
)
from app.features.payments.adapters.portal import SqlPortalStatements
from app.features.payments.adapters.storage import (
    FeesOfParcels,
    ParcelsWaiting,
    RefundLimitFromSettings,
    SqlBills,
    SqlCases,
    SqlPayments,
    SqlReceivedMoney,
    SqlRefundOrders,
    SqlSweeps,
    TimesFromSettings,
)
from app.features.payments.commands.asking import AskForFees, AskingForFees
from app.features.payments.commands.checking import Checking
from app.features.payments.commands.finance import FinanceDesk
from app.features.payments.commands.hearing import Hearing
from app.features.payments.commands.matching import MatchDesk
from app.features.payments.commands.paying_out import PayingOut, PayoutDesk, SentByHand
from app.features.payments.commands.payout_numbers import PayoutNumberCommands, SetPayoutNumber
from app.features.payments.commands.prompting import Prompting
from app.features.payments.commands.reading_portal import PortalFile, ReadingPortal
from app.features.payments.commands.refunding import (
    GiveBackForParcel,
    RefundDesk,
    Refunding,
    Returned,
)
from app.features.payments.commands.settling import Settling
from app.features.payments.commands.sweeping import Sweeping
from app.features.payments.commands.throttle import PromptThrottle
from app.features.payments.domain.provider import ProviderEvent, StatusAnswer
from app.features.payments.events import QUERY_DUE, SWEEP_DUE
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import (
    CarriageTerms,
    ClaimsToPay,
    ListUnavailable,
    PayableClaim,
    PaymentProvider,
    SellerAdministrators,
    Transfer,
    UnreadableReport,
)
from app.features.payments.queries import (
    FeeQueries,
    FinanceQueries,
    PayerCard,
    ReceivedCard,
    paid_for,
    unasked_payments,
    waiting_payments,
)
from app.features.payments.queries.ledger import LedgerQueries, SellerNames
from app.features.payments.queries.matches import MatchQueries, PortalQueries
from app.features.payments.queries.payouts import OwnPayoutNumber, PayeeCard, PayoutQueries
from app.features.payments.queries.receipts import ReceiptQueries
from app.features.payments.queries.statements import StatementQueries
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.consumers import Work
from app.shared.jobs import Job, job_context
from app.shared.limits import RateLimiter
from app.shared.logs import log_event
from app.shared.network import ClientAddress
from app.shared.pagination import Page, PageRequest
from app.shared.ports import AuditRecord, Subject
from app.shared.request_context import Actor
from app.shared.settings import PaymentSettings
from app.shared.standing import IsOwn, NamesOf
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork

__all__ = [
    "AskForFees",
    "GiveBackForParcel",
    "NoMoneyCanComeError",
    "PaymentDesk",
    "PaymentProvider",
    "PayoutDesk",
    "PortalFile",
    "RefundDesk",
    "Returned",
    "SentByHand",
    "SetPayoutNumber",
    "UnreadableReport",
    "paid_for",
    "provider_from",
]

logger = logging.getLogger(__name__)
AT_ONCE = 200
BY_HAND_ONLY = "mpesa"
"""Whose portal people use when no provider is set up."""


ClaimsOf = Callable[[UnitOfWork], ClaimsToPay]
"""What claims have decided, in the transaction that pays it."""


AdministratorsOf = Callable[[UnitOfWork], SellerAdministrators]


@dataclass(frozen=True)
class PaymentDesk:
    """What the web server needs. It sends no prompt itself: the worker does."""

    provider: PaymentProvider | None
    report_secret: str | None
    reports_from: Sequence[IPv4Network | IPv6Network]
    paybill: str | None
    carriage_terms: CarriageTerms
    claims: ClaimsOf
    administrators: AdministratorsOf
    seller_names: SellerNames

    def may_report(self, address: ClientAddress) -> bool:
        if not self.reports_from:
            return True
        return address.value is not None and any(
            ip_address(address.value) in network for network in self.reports_from
        )


def desk_from(
    settings: PaymentSettings,
    clock: Clock,
    terms: CarriageTerms,
    claims: ClaimsOf,
    administrators: AdministratorsOf,
    seller_names: SellerNames,
) -> PaymentDesk:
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
        claims,
        administrators,
        seller_names,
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
        SqlRefundOrders(uow.session, uow.context.now()),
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


def match_days(provider: Callable[[], PaymentProvider]) -> Job:
    """One day at each run, the oldest first, so that a week without a worker is caught up."""

    def run(transactions: Transactions, clock: Clock) -> int:
        name = provider().name
        with transactions.begin(job_context(clock)) as uow:
            matches = SqlMatches(uow.session, clock.now())
            changed = matches.close_settled()
            due = matches.next_day(name, clock.now())
            found = matches.match(name, due[0], is_whole=due[1]) if due else None
        if due is not None and found is not None:
            log_event(
                logger,
                logging.INFO,
                "payments.matched",
                day=due[0].isoformat(),
                is_whole=due[1],
                differences=found,
            )
        return changed + (found is not None)

    return Job("payments.match_days", run)


class _NoClaims:
    def payable(self, claim_id: UUID) -> PayableClaim | None:
        raise AssertionError("time alone asks no claim")

    def paid(self, claim_id: UUID, part: str, reference: str, paid_at: datetime) -> None:
        raise AssertionError("time alone pays no claim")


def _no_claims(uow: UnitOfWork) -> ClaimsToPay:
    return _NoClaims()


ConfirmFee = Callable[[UnitOfWork, UUID, UUID], bool]
"""Lets a parcel travel. False when it was cancelled by then."""


def _refunding(uow: UnitOfWork, claims: ClaimsOf, *, can_send: bool) -> Refunding:
    payments, bills = _payments(uow), _bills(uow)
    return Refunding(
        uow.context,
        _settling(uow, payments, bills),
        payments,
        bills,
        SqlCases(uow.session),
        SqlRefundOrders(uow.session, uow.context.now()),
        uow.outbox,
        uow.audit,
        claims(uow),
        can_send=can_send,
    )


def match_desk(uow: UnitOfWork, is_own: IsOwn) -> MatchDesk:
    return MatchDesk(
        uow.context,
        PaymentPolicy(),
        SqlMatches(uow.session, uow.context.now()),
        uow.audit,
        Uninvolved(partial(is_own, uow.session)),
    )


def reading_portal(uow: UnitOfWork, desk: PaymentDesk) -> ReadingPortal:
    now = uow.context.now()
    return ReadingPortal(
        uow.context,
        PaymentPolicy(),
        SqlPortalStatements(uow.session, now),
        SqlMatches(uow.session, now),
        uow.audit,
        desk.provider.name if desk.provider else BY_HAND_ONLY,
        desk.paybill,
    )


def portal_queries(session: Session, names_of: NamesOf) -> PortalQueries:
    return PortalQueries(session, PaymentPolicy(), names_of)


def receipt_queries(session: Session) -> ReceiptQueries:
    return ReceiptQueries(session, PaymentPolicy())


def write_ledger(uow: UnitOfWork, desk: PaymentDesk, first: date) -> str:
    queries = LedgerQueries(uow.session, PaymentPolicy(), desk.seller_names)
    text = queries.file(uow.context.actor, first)
    subject = Subject("user", uow.context.actor.id or UUID(int=0))
    uow.audit.record(AuditRecord("ledger.taken", subject, {"month": f"{first:%Y-%m}"}))
    return text


def refund_desk(uow: UnitOfWork, desk: PaymentDesk, is_own: IsOwn) -> RefundDesk:
    payments, bills, now = _payments(uow), _bills(uow), uow.context.now()
    cases, orders = SqlCases(uow.session), SqlRefundOrders(uow.session, now)
    settling = _settling(uow, payments, bills)
    can_send = desk.provider is not None and desk.provider.can_refund
    return RefundDesk(
        uow.context,
        PaymentPolicy(),
        Refunding(
            uow.context,
            settling,
            payments,
            bills,
            cases,
            orders,
            uow.outbox,
            uow.audit,
            desk.claims(uow),
            can_send=can_send,
        ),
        settling,
        payments,
        bills,
        cases,
        orders,
        SqlReceivedMoney(uow.session, now),
        ParcelsWaiting(uow.session),
        desk.claims(uow),
        RefundLimitFromSettings(SqlSettingValues(uow.session)),
        Uninvolved(partial(is_own, uow.session)),
    )


def fee_settled(
    uow: UnitOfWork,
    parcel_id: UUID,
    payment_id: UUID,
    confirm: ConfirmFee,
    claims: ClaimsOf,
    *,
    can_send: bool,
) -> None:
    if not confirm(uow, parcel_id, payment_id):
        refund_cancelled(uow, parcel_id, claims, can_send=can_send)


def refund_cancelled(uow: UnitOfWork, parcel_id: UUID, claims: ClaimsOf, *, can_send: bool) -> None:
    """Comes again when the receipt is not known yet, which the list brings within the hour."""
    _refunding(uow, claims, can_send=can_send).for_cancelled(parcel_id)


def hear_refund(uow: UnitOfWork, event: ProviderEvent, claims: ClaimsOf) -> bool:
    return _refunding(uow, claims, can_send=False).result_came(event)


def send_refund(work: Work, provider: PaymentProvider, refund_id: UUID, claims: ClaimsOf) -> None:
    with work.unit_of_work() as uow:
        request = _refunding(uow, claims, can_send=provider.can_refund).begin_sending(refund_id)
    if request is None:
        return
    reply = provider.request_refund(request)
    with work.unit_of_work() as uow:
        _refunding(uow, claims, can_send=provider.can_refund).finish_sending(refund_id, reply)
    log_event(
        logger,
        logging.INFO,
        "payment.refund_sent",
        payment_id=str(refund_id),
        reply=type(reply).__name__,
    )


def fee_queries(session: Session, desk: PaymentDesk) -> FeeQueries:
    return FeeQueries(session, PaymentPolicy(), desk.paybill)


def match_queries(session: Session, names_of: NamesOf, now: datetime) -> MatchQueries:
    return MatchQueries(session, PaymentPolicy(), names_of, now)


def _paying_out(uow: UnitOfWork, claims: ClaimsOf) -> PayingOut:
    session, now = uow.session, uow.context.now()
    return PayingOut(
        uow.context,
        _payments(uow),
        SqlPayoutNumbers(session, now),
        SqlPayoutOrders(session, now),
        claims(uow),
        SqlCases(session),
        TimesFromSettings(SqlSettingValues(session)),
        uow.outbox,
        uow.audit,
    )


def payout_desk(uow: UnitOfWork, desk: PaymentDesk, is_own: IsOwn) -> PayoutDesk:
    session, now, payments = uow.session, uow.context.now(), _payments(uow)
    numbers, orders = SqlPayoutNumbers(session, now), SqlPayoutOrders(session, now)
    claims, provider = desk.claims(uow), desk.provider
    paying = PayingOut(
        uow.context,
        payments,
        numbers,
        orders,
        claims,
        SqlCases(session),
        TimesFromSettings(SqlSettingValues(session)),
        uow.outbox,
        uow.audit,
    )
    return PayoutDesk(
        uow.context,
        PaymentPolicy(),
        paying,
        payments,
        numbers,
        orders,
        SqlRefundOrders(session, now),
        claims,
        PayoutRulesFromSettings(SqlSettingValues(session)),
        Uninvolved(partial(is_own, session)),
        provider.name if provider else BY_HAND_ONLY,
        provider.can_pay_out if provider else lambda money: False,
    )


def hear_payout(uow: UnitOfWork, event: ProviderEvent, claims: ClaimsOf) -> bool:
    return _paying_out(uow, claims).result_came(event)


def send_payout(work: Work, provider: PaymentProvider, order_id: UUID, claims: ClaimsOf) -> None:
    with work.unit_of_work() as uow:
        request = _paying_out(uow, claims).begin_sending(order_id)
    if request is None:
        return
    reply = provider.request_payout(request)
    with work.unit_of_work() as uow:
        _paying_out(uow, claims).finish_sending(order_id, reply)
    log_event(
        logger,
        logging.INFO,
        "payment.payout_sent",
        payment_id=str(order_id),
        reply=type(reply).__name__,
    )


def payout_number_commands(uow: UnitOfWork, desk: PaymentDesk) -> PayoutNumberCommands:
    return PayoutNumberCommands(
        uow.context,
        PaymentPolicy(),
        SqlPayoutNumbers(uow.session, uow.context.now()),
        desk.administrators(uow),
        uow.audit,
    )


def payout_queries(session: Session, names_of: NamesOf) -> PayoutQueries:
    return PayoutQueries(session, PaymentPolicy(), names_of)


def own_payout_number(
    session: Session, actor: Actor, names_of: NamesOf, now: datetime
) -> OwnPayoutNumber:
    wait = PayoutRulesFromSettings(SqlSettingValues(session)).payout_number_wait(now)
    return payout_queries(session, names_of).own_number(actor, wait)


def show_payee(uow: UnitOfWork, order_id: UUID, names_of: NamesOf) -> PayeeCard:
    card = payout_queries(uow.session, names_of).payee_of(uow.context.actor, order_id)
    uow.audit.record(AuditRecord("payout.payee_read", Subject("payout_order", order_id), {}))
    return card


def statement_queries(session: Session) -> StatementQueries:
    return StatementQueries(session, PaymentPolicy())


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


def show_payer(uow: UnitOfWork, order_id: UUID) -> PayerCard:
    """A whole number is seen by one person at a time, and that leaves a record."""
    card = finance_queries(uow.session, uow.context.now()).payer_of(uow.context.actor, order_id)
    uow.audit.record(AuditRecord("refund.payer_read", Subject("refund_order", order_id), {}))
    return card


def _watch(uow: UnitOfWork, payment_id: UUID) -> bool:
    """A payout belongs to a claim and to no bill. Its watch asks no claim anything."""
    return _checking(uow).watch(payment_id) or _paying_out(uow, _no_claims).watch(payment_id)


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
            changed += _watch(uow, payment_id)
    for payment_id in set(unasked) - set(waiting):
        with transactions.begin(job_context(clock)) as uow:
            uow.outbox.enqueue(QUERY_DUE, {}, subject=Subject("payment", payment_id))
    return changed


WATCH_PAYMENTS = Job("payments.watch", watch_payments)
