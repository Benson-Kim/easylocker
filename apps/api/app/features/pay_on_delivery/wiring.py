from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.parcels.commands.disclosure import DisclosureLog, Shown
from app.features.parcels.queries import handing_over_to_recipient, recipient_contact
from app.features.pay_on_delivery.adapters import (
    LockedParcels,
    SqlCodRecords,
    SqlPayees,
    TimesFromSettings,
)
from app.features.pay_on_delivery.commands.answering import Answering
from app.features.pay_on_delivery.commands.asking import Asking
from app.features.pay_on_delivery.commands.chasing import Chasing
from app.features.pay_on_delivery.commands.claiming import Claiming
from app.features.pay_on_delivery.commands.expecting import Expecting
from app.features.pay_on_delivery.commands.payee import PayeeCommands
from app.features.pay_on_delivery.commands.settling import Settling
from app.features.pay_on_delivery.domain.record import AnswerTimes, CodStatus
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.ports import (
    MoneyToSettle,
    PeopleWhoAnswer,
    RecipientUpdate,
    SellerAdministrators,
    SellerQuestion,
    SellerReminder,
)
from app.features.pay_on_delivery.queries import (
    CounterCard,
    PaymentCard,
    PayOnDeliveryQueries,
    counter_card,
)
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.errors import NotFound
from app.shared.jobs import Job, job_context
from app.shared.pagination import Page, PageRequest
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import IsOwn
from app.shared.uninvolved import Uninvolved
from app.shared.uow import Transactions, UnitOfWork
from easylocker_rules import Holder

DUE_AT_ONCE = 100
ROLL_OUT = timedelta(days=2)
"""How far back parcels are looked at that the previous release may have booked."""


@dataclass(frozen=True)
class CounterPartners:
    """sender proves which device asks, from the request as it was sent and its signature. holder
    is whom an active device speaks for."""

    sender: Callable[[Session, UUID, bytes, str], Actor | None]
    holder: Callable[[Session, UUID], Holder | None]


@dataclass(frozen=True)
class PayeePartners:
    administrators: Callable[[UnitOfWork], SellerAdministrators]


def expecting(uow: UnitOfWork) -> Expecting:
    return Expecting(uow.context, SqlCodRecords(uow.session), uow.audit)


def claiming(uow: UnitOfWork, people: PeopleWhoAnswer) -> Claiming:
    """For whatever hears a recipient say that they paid. It has locked the parcel and checked
    who heard it."""
    return Claiming(
        uow.context, SqlCodRecords(uow.session), _rules(uow), people, uow.audit, uow.outbox
    )


def asking(uow: UnitOfWork) -> Asking:
    return Asking(uow.context, LockedParcels(uow), SqlCodRecords(uow.session))


def _rules(uow: UnitOfWork) -> TimesFromSettings:
    return TimesFromSettings(SqlSettingValues(uow.session))


def times_of_claims(session: Session, now: datetime) -> tuple[AnswerTimes, int]:
    """When what happens to a claim without an answer, and how often one can be made."""
    rules = TimesFromSettings(SqlSettingValues(session))
    return rules.at(now), rules.rules_at(now).max_claims


def answering(uow: UnitOfWork) -> Answering:
    return Answering(
        uow.context,
        PayOnDeliveryPolicy(),
        LockedParcels(uow),
        SqlCodRecords(uow.session),
        _rules(uow),
        uow.audit,
        uow.outbox,
    )


def settling(uow: UnitOfWork, is_own: IsOwn) -> Settling:
    return Settling(
        uow.context,
        PayOnDeliveryPolicy(),
        LockedParcels(uow),
        SqlCodRecords(uow.session),
        uow.audit,
        Uninvolved(partial(is_own, uow.session)),
    )


def chasing(uow: UnitOfWork) -> Chasing:
    return Chasing(
        uow.context, LockedParcels(uow), SqlCodRecords(uow.session), uow.audit, uow.outbox
    )


def payment_at_the_counter(
    session: Session, partners: CounterPartners, device_id: UUID, parcel_id: UUID
) -> CounterCard:
    """Only for the device of whoever is about to give this parcel to its recipient. Anything else
    is reported as missing, so nobody can collect the numbers of sellers."""
    holder = partners.holder(session, device_id)
    if holder is None or handing_over_to_recipient(session, parcel_id) != holder:
        raise NotFound("No payment is expected here for this parcel.")
    return counter_card(session, parcel_id)


def payee_commands(uow: UnitOfWork, partners: PayeePartners) -> PayeeCommands:
    return PayeeCommands(
        uow.context,
        PayOnDeliveryPolicy(),
        SqlPayees(uow.session),
        partners.administrators(uow),
        uow.audit,
    )


def pay_on_delivery_queries(session: Session) -> PayOnDeliveryQueries:
    return PayOnDeliveryQueries(session, PayOnDeliveryPolicy())


def show_payments(
    uow: UnitOfWork,
    statuses: Collection[CodStatus],
    paging: PageRequest,
    *,
    with_support: bool,
    to_settle: bool | None,
) -> Page[PaymentCard]:
    """For a person. When staff read about another organisation's recipients, the record of it
    commits before the page is sent."""
    queries = pay_on_delivery_queries(uow.session)
    page = queries.page(
        uow.context.actor, statuses, paging, with_support=with_support, to_settle=to_settle
    )
    shown = [Shown(item.parcel_id, item.seller_id) for item in page.items]
    DisclosureLog(uow.context, uow.audit).listed("parcels", shown, None)
    return page


def show_payment(uow: UnitOfWork, parcel_id: UUID) -> PaymentCard:
    found = pay_on_delivery_queries(uow.session).one(uow.context.actor, parcel_id)
    shown = Shown(found.parcel_id, found.seller_id)
    DisclosureLog(uow.context, uow.audit).opened("parcels", shown)
    return found


def seller_question(
    uow: UnitOfWork, people: PeopleWhoAnswer, parcel_id: UUID, person_id: UUID, claim: int
) -> SellerQuestion | None:
    """None once the seller answered, when a newer claim is asked about, or when this person
    cannot answer any more."""
    record = SqlCodRecords(uow.session).find(parcel_id)
    contact = recipient_contact(uow.session, parcel_id)
    if record is None or contact is None or not record.awaits_answer or record.claims != claim:
        return None
    phone = people.phone_of(record.seller_id, person_id)
    if phone is None or record.claimed_at is None:
        return None
    return SellerQuestion(
        parcel_id,
        record.seller_id,
        person_id,
        contact[0],
        record.expected,
        record.payee.described if record.payee else None,
        phone,
        record.claim_made_at or record.claimed_at,
        record.claimed_at,
    )


def claim_now(uow: UnitOfWork, parcel_id: UUID) -> int:
    record = SqlCodRecords(uow.session).find(parcel_id)
    return record.claims if record else 0


def seller_reminder(uow: UnitOfWork, parcel_id: UUID) -> SellerReminder | None:
    """None once the seller has answered."""
    record = SqlCodRecords(uow.session).find(parcel_id)
    contact = recipient_contact(uow.session, parcel_id)
    if record is None or contact is None or not record.awaits_answer:
        return None
    return SellerReminder(record.seller_id, parcel_id, contact[0], record.expected)


def recipient_update(uow: UnitOfWork, parcel_id: UUID, *, answered: bool) -> RecipientUpdate | None:
    """None when it is no longer true, or when nobody told the recipient to wait."""
    record = SqlCodRecords(uow.session).find(parcel_id)
    contact = recipient_contact(uow.session, parcel_id)
    if record is None or contact is None or not record.was_told_to_wait:
        return None
    if record.awaits_answer == answered:
        return None
    is_over = record.wait_ended_at is not None and record.awaits_answer
    return RecipientUpdate(parcel_id, contact[0], contact[1], record.status, is_over)


def money_to_settle(uow: UnitOfWork, parcel_id: UUID) -> MoneyToSettle | None:
    """None once it is settled."""
    record = SqlCodRecords(uow.session).find(parcel_id)
    contact = recipient_contact(uow.session, parcel_id)
    if record is None or contact is None or not record.is_to_settle:
        return None
    return MoneyToSettle(
        parcel_id,
        record.seller_id,
        contact[0],
        record.expected,
        contact[1],
        record.status,
        record.repaid_at is not None,
    )


def chase_answers(transactions: Transactions, clock: Clock) -> int:
    """One transaction for each parcel. All of them use the times that are in force now."""
    with transactions.sessions() as session:
        times = TimesFromSettings(SqlSettingValues(session)).at(clock.now())
        records, now = SqlCodRecords(session), clock.now()
        due = [
            *records.due(times, now, DUE_AT_ONCE),
            *records.to_open(DUE_AT_ONCE),
            *records.settlements_due(times, now, DUE_AT_ONCE),
        ]
    taken = 0
    for parcel_id in due:
        with transactions.begin(job_context(clock)) as uow:
            taken += chasing(uow).chase(parcel_id, times)
    return taken


def record_missing(transactions: Transactions, clock: Clock) -> int:
    """The release before this one books without writing down who is paid. Its parcels would have
    no payment to confirm. Remove this job in the next release."""
    with transactions.sessions() as session:
        found = SqlCodRecords(session).missing(clock.now() - ROLL_OUT, DUE_AT_ONCE)
    added = 0
    for payment in found:
        with transactions.begin(job_context(clock)) as uow:
            parcel = LockedParcels(uow).lock(payment.parcel_id)
            owned = SqlCodRecords(uow.session).is_owned(
                Scope.all_organisations(), payment.parcel_id
            )
            if parcel is None or owned:
                continue
            expecting(uow).expect(payment.parcel_id, payment.seller_id, payment.expected, None)
            added += 1
    return added


CHASE_ANSWERS = Job("pay_on_delivery.chase_answers", chase_answers)
RECORD_MISSING = Job("pay_on_delivery.record_missing", record_missing)
