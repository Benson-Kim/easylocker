import logging
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.messages.adapters.chosen import NothingCanBeSentError, providers_from
from app.features.messages.adapters.rules import RulesFromSettings
from app.features.messages.adapters.storage import (
    SqlEarlyReports,
    SqlMessages,
    SqlOutages,
    SqlPreferences,
    SqlRoutes,
)
from app.features.messages.commands.choosing import Choosing
from app.features.messages.commands.outcomes import Outcomes
from app.features.messages.commands.planning import Planning
from app.features.messages.commands.reporting import Reporting
from app.features.messages.commands.sending import Later, Sending, Settled
from app.features.messages.commands.telling import Draft, Telling
from app.features.messages.commands.watching import Watching
from app.features.messages.domain.kinds import Kind, Language, Wish
from app.features.messages.domain.message import About, MessageStatus, Report
from app.features.messages.domain.numbers import ParcelNumber
from app.features.messages.domain.opening_words import opening_words
from app.features.messages.domain.templates import WISHES, in_words
from app.features.messages.domain.wording import safe_name, septets
from app.features.messages.policy import MessagePolicy
from app.features.messages.ports import (
    NOT_NEEDED,
    Contact,
    Facts,
    LateRules,
    ParcelsToTellAbout,
    Preference,
    Recipients,
    SmsProvider,
    Standing,
    UnreadableReport,
)
from app.features.messages.queries import (
    MessageCard,
    MessageQueries,
    MessageSummary,
    SentCard,
    sent_to_phone,
    sent_to_recipient,
)
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.consumers import Work
from app.shared.errors import NotFound
from app.shared.jobs import Job, job_context
from app.shared.logs import log_event
from app.shared.pagination import Page, PageRequest
from app.shared.ports import AuditRecord, Subject
from app.shared.secret import Secret
from app.shared.settings import MessageSettings
from app.shared.uow import Transactions, UnitOfWork

__all__ = [
    "NOT_NEEDED",
    "About",
    "Draft",
    "Kind",
    "Language",
    "NothingCanBeSentError",
    "ParcelNumber",
    "Standing",
    "UnreadableReport",
    "in_words",
    "opening_words",
    "providers_from",
    "safe_name",
    "septets",
]

logger = logging.getLogger(__name__)

LEAST_FOR_A_CALL = timedelta(seconds=2)
SPARE = timedelta(seconds=1)
BETWEEN_ROUNDS = timedelta(seconds=30)


@dataclass(frozen=True)
class MessagePartners:
    """What other features supply, each for the transaction it joins."""

    facts: Callable[[UnitOfWork], Facts]
    parcels: Callable[[UnitOfWork], ParcelsToTellAbout]
    recipients: Callable[[UnitOfWork], Recipients]


def _rules(uow: UnitOfWork) -> RulesFromSettings:
    return RulesFromSettings(SqlSettingValues(uow.session))


def _messages(uow: UnitOfWork) -> SqlMessages:
    return SqlMessages(uow.session, uow.context.now())


def telling(uow: UnitOfWork) -> Telling:
    return Telling(uow.context, _messages(uow), uow.outbox, _rules(uow))


def sending(
    uow: UnitOfWork, partners: MessagePartners, providers: Sequence[SmsProvider]
) -> Sending:
    rules = _rules(uow)
    return Sending(
        uow.context,
        _messages(uow),
        partners.facts(uow),
        SqlPreferences(uow.session),
        SqlRoutes(uow.session),
        SqlEarlyReports(uow.session),
        rules,
        uow.outbox,
        Outcomes(uow.outbox, rules),
        providers,
    )


def reporting(uow: UnitOfWork) -> Reporting:
    rules = _rules(uow)
    return Reporting(
        uow.context,
        _messages(uow),
        SqlEarlyReports(uow.session),
        SqlRoutes(uow.session),
        rules,
        uow.outbox,
        Outcomes(uow.outbox, rules),
    )


def planning(uow: UnitOfWork, partners: MessagePartners) -> Planning:
    return Planning(uow.context, partners.parcels(uow), _messages(uow), telling(uow), _rules(uow))


def contact_now(session: Session, now: datetime) -> Contact:
    return RulesFromSettings(SqlSettingValues(session)).contact(now)


def late_rules(session: Session, now: datetime) -> LateRules:
    return RulesFromSettings(SqlSettingValues(session)).late_at(now)


@dataclass(frozen=True)
class ExpectedDay:
    day: date
    is_late: bool


def expected_day(
    session: Session, parcel_id: UUID, left_at: datetime, now: datetime, *, is_out: bool
) -> ExpectedDay:
    """The day its recipient was last told, or else the one that anybody would work out."""
    rules = late_rules(session, now)
    first = rules.pace.expected(left_at, rules.calendar)
    told, _ = SqlMessages(session, now).last_told([parcel_id], Kind.LATE).get(parcel_id, (first, 0))
    day = max(first, told)
    return ExpectedDay(day, rules.pace.is_late(day, now, rules.calendar, is_out=is_out))


def deliver(
    work: Work, partners: MessagePartners, providers: Sequence[SmsProvider], message_id: UUID
) -> Later | Settled:
    """Tries each provider at most once, as long as there is time. No transaction is open while a
    provider is called."""
    for _ in providers:
        with work.unit_of_work() as uow:
            step = sending(uow, partners, providers).prepare(message_id)
            slowest = _rules(uow).at(work.clock.now()).provider_timeout
        if isinstance(step, Later | Settled):
            return step
        left = max(min(slowest, work.time_left() - SPARE), LEAST_FOR_A_CALL)
        answer = step.provider.send(step.sms, left)
        with work.unit_of_work() as uow:
            taken = sending(uow, partners, providers).finish(message_id, step.attempt_id, answer)
        log_event(
            logger,
            logging.INFO if taken else logging.WARNING,
            "message.taken" if taken else "message.not_taken",
            message_id=str(message_id),
            provider=step.provider.name,
            because=getattr(answer, "because", None),
        )
        if taken:
            return Settled(taken=True)
        if work.time_left() < slowest + SPARE:
            break
    return Later(BETWEEN_ROUNDS)


def look_for_report(
    work: Work, providers: Sequence[SmsProvider], message_id: UUID, attempt_id: UUID
) -> None:
    """The time for a report is over. A provider that can be asked is asked once first."""
    with work.unit_of_work() as uow:
        awaited = reporting(uow).awaited(message_id, attempt_id)
        slowest = _rules(uow).at(work.clock.now()).provider_timeout
    if awaited is None:
        return
    name, reference = awaited
    provider = next((provider for provider in providers if provider.name == name), None)
    report = None
    if provider and provider.can_be_asked and reference:
        report = provider.ask(reference, min(slowest, max(work.time_left(), LEAST_FOR_A_CALL)))
    with work.unit_of_work() as uow:
        if report is not None:
            reporting(uow).take(name, report)
        else:
            reporting(uow).missing(message_id, attempt_id)


def take_report(uow: UnitOfWork, provider: str, report: Report) -> bool:
    return reporting(uow).take(provider, report)


def give_up(uow: UnitOfWork, message_id: UUID) -> None:
    reporting(uow).gave_up(message_id)


def show_messages_of_parcel(
    uow: UnitOfWork, partners: MessagePartners, parcel_id: UUID, paging: PageRequest
) -> Page[MessageCard]:
    """For staff. The record of who looked commits before the page is sent."""
    page = _queries(uow, partners).of_parcel(uow.context.actor, parcel_id, paging)
    if not page.items and partners.parcels(uow).news(parcel_id) is None:
        raise NotFound("Parcel not found.")
    _record(uow, Subject("parcel", parcel_id), {"shown": len(page.items)})
    return page


def show_messages(
    uow: UnitOfWork,
    partners: MessagePartners,
    status: MessageStatus | None,
    kind: Kind | None,
    paging: PageRequest,
) -> Page[MessageCard]:
    page = _queries(uow, partners).page(uow.context.actor, status, kind, paging)
    if page.items:
        seen = [str(item.id) for item in page.items]
        _record(uow, Subject("message", page.items[0].id), {"messages": seen})
    return page


def _record(uow: UnitOfWork, subject: Subject, snapshot: dict[str, Any]) -> None:
    uow.audit.record(AuditRecord("messages.listed", subject, snapshot))


def summary(
    session: Session, actor: Any, since: datetime, now: datetime, providers: Sequence[str]
) -> MessageSummary:
    queries = MessageQueries(session, MessagePolicy(), lambda parcel_ids: {})
    return queries.summary(actor, since, now, providers)


def _queries(uow: UnitOfWork, partners: MessagePartners) -> MessageQueries:
    return MessageQueries(uow.session, MessagePolicy(), partners.recipients(uow).corrected_at)


def show_sent_to_recipient(
    uow: UnitOfWork, partners: MessagePartners, parcel_id: UUID
) -> Sequence[SentCard]:
    """For "is this SMS real?": when we wrote to the number the parcel has now, and what kind of
    message it was. Never what it said. The caller has let this recipient in."""
    since = partners.recipients(uow).corrected_at([parcel_id]).get(parcel_id)
    return sent_to_recipient(uow.session, parcel_id, since=since)


def last_sent_to_phone(
    uow: UnitOfWork,
    partners: MessagePartners,
    parcel_ids: Collection[UUID],
    person_id: UUID | None,
    since: datetime,
    at_most: int,
) -> Sequence[SentCard]:
    """For "is this SMS real?" from somebody whose phone the network has named."""
    corrected = partners.recipients(uow).corrected_at(parcel_ids)
    return sent_to_phone(uow.session, parcel_ids, person_id, corrected, since, at_most)


def language_of(uow: UnitOfWork, phone: Secret) -> Language:
    """What this phone gets its messages in."""
    chosen = SqlPreferences(uow.session).of(phone)
    return chosen.language if chosen else _rules(uow).at(uow.context.now()).language


def choose_language(uow: UnitOfWork, phone: Secret, language: Language) -> None:
    """For every later message. What was stopped stays stopped."""
    preferences = SqlPreferences(uow.session)
    before = preferences.of(phone)
    chosen = Preference(language, before.stopped if before else ())
    preferences.save(phone, chosen, uow.context.now())


def tell(uow: UnitOfWork, draft: Draft) -> None:
    telling(uow).tell(draft)


def usual_language(session: Session, now: datetime) -> Language:
    return RulesFromSettings(SqlSettingValues(session)).at(now).language


def tell_phone_check(uow: UnitOfWork, parcel_id: UUID, check_id: UUID, wish: Wish) -> None:
    """Sends the code of a check to the recipient's phone, once for each check. The code is asked
    for when the message leaves. The caller limits how often somebody may ask."""
    fields = {"check": str(check_id), "wish": dict(WISHES[wish])}
    draft = Draft(f"phone_check:{check_id}", Kind.PHONE_CHECK, About(parcel_id=parcel_id), fields)
    telling(uow).tell(draft)


def choose_for_recipient(
    uow: UnitOfWork,
    partners: MessagePartners,
    parcel_id: UUID,
    language: Language,
    stopped: Collection[Kind],
) -> Preference:
    """The caller has let this recipient in."""
    recipients, preferences = partners.recipients(uow), SqlPreferences(uow.session)
    return Choosing(uow.context, recipients, preferences, uow.audit).choose(
        parcel_id, language, stopped
    )


@dataclass(frozen=True)
class MessageDesk:
    """What the web server needs: who can report to it, under which secret, and what the pages for
    recipients say about us."""

    providers: Sequence[SmsProvider]
    report_secret: str | None
    sender_names: Sequence[str]

    def provider(self, name: str) -> SmsProvider | None:
        return next((provider for provider in self.providers if provider.name == name), None)


def desk_from(settings: MessageSettings) -> MessageDesk:
    """The web server sends nothing itself, and phones, shops and trackers need it when no SMS
    leaves. So it starts without a provider, and says so in its log and in the summary. The worker,
    which sends, does not start."""
    try:
        providers = providers_from(settings)
    except NothingCanBeSentError as missing:
        log_event(logger, logging.ERROR, "messages.nothing_can_be_sent", failure=missing)
        providers = ()
    secret = settings.sms_report_secret
    names = {
        "africastalking": settings.africastalking_sender,
        "infobip": settings.infobip_sender,
    }
    return MessageDesk(
        providers,
        secret.get_secret_value() if secret else None,
        [sender for name in settings.sms_providers if (sender := names.get(name))],
    )


def message_jobs(partners: MessagePartners) -> list[Job]:
    def announce_last_days(transactions: Transactions, clock: Clock) -> int:
        with transactions.begin(job_context(clock)) as uow:
            return planning(uow, partners).announce_last_days()

    def announce_late(transactions: Transactions, clock: Clock) -> int:
        with transactions.begin(job_context(clock)) as uow:
            return planning(uow, partners).announce_late()

    def watch(transactions: Transactions, clock: Clock) -> int:
        with transactions.begin(job_context(clock)) as uow:
            news = Watching(
                uow.context, _messages(uow), SqlOutages(uow.session), _rules(uow)
            ).look()
        if news is None:
            return 0
        level = logging.WARNING if news.is_over else logging.CRITICAL
        event = "messages.get_out_again" if news.is_over else "messages.nothing_gets_out"
        log_event(logger, level, event, since=news.began_at.isoformat())
        return 1

    def forget(transactions: Transactions, clock: Clock) -> int:
        with transactions.begin(job_context(clock)) as uow:
            return reporting(uow).forget_early_reports()

    return [
        Job("messages.announce_last_days", announce_last_days),
        Job("messages.announce_late", announce_late),
        Job("messages.watch", watch),
        Job("messages.forget_early_reports", forget),
    ]
