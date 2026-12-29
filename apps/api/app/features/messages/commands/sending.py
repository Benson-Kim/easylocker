from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.features.messages.commands.outcomes import Outcomes
from app.features.messages.commands.telling import send_due
from app.features.messages.domain.failure import Failure, Unsent
from app.features.messages.domain.kinds import CAN_BE_STOPPED, CAN_WAIT
from app.features.messages.domain.message import (
    GIVEN_WHOLE,
    WARNED,
    Accepted,
    Answer,
    Attempt,
    AttemptStatus,
    NoAnswer,
    OutgoingMessage,
    Refused,
)
from app.features.messages.domain.routes import Next, next_step
from app.features.messages.domain.templates import render
from app.features.messages.events import REPORT_DUE
from app.features.messages.ports import (
    EarlyReports,
    Facts,
    MessageRules,
    Messages,
    Preferences,
    Routes,
    RulesInForce,
    Sms,
    SmsProvider,
    Standing,
)
from app.shared.ports import Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret

ANSWER_LOST_AFTER = timedelta(minutes=2)


@dataclass(frozen=True)
class ToSend:
    attempt_id: UUID
    provider: SmsProvider
    sms: Sms


@dataclass(frozen=True)
class Later:
    after: timedelta


@dataclass(frozen=True)
class Settled:
    """Nothing is left to do now. `taken` says that a provider has it."""

    taken: bool


class Sending:
    """The two halves of one attempt. The call to the provider is between their transactions."""

    def __init__(
        self,
        context: RequestContext,
        messages: Messages,
        facts: Facts,
        preferences: Preferences,
        routes: Routes,
        early: EarlyReports,
        rules: RulesInForce,
        outbox: Outbox,
        outcomes: Outcomes,
        providers: Sequence[SmsProvider],
    ) -> None:
        self._context = context
        self._messages = messages
        self._facts = facts
        self._preferences = preferences
        self._routes = routes
        self._early = early
        self._rules = rules
        self._outbox = outbox
        self._outcomes = outcomes
        self._providers = {provider.name: provider for provider in providers}

    def prepare(self, message_id: UUID) -> ToSend | Later | Settled:
        now = self._context.now()
        message = self._messages.lock(message_id)
        if message is None:
            return Settled(taken=False)
        before = message.version
        going_on = message.being_sent
        if going_on is not None:
            lost_at = going_on.started_at + ANSWER_LOST_AFTER
            if now < lost_at:
                return Later(lost_at - now)
            message.lost_its_answer(now)
        if not message.is_waiting:
            return Settled(taken=message.sends > 0)
        step = self._decide(message, self._rules.at(now), now)
        if message.version != before:
            self._messages.save(message, before)
        return step

    def _decide(
        self, message: OutgoingMessage, rules: MessageRules, now: datetime
    ) -> ToSend | Later | Settled:
        standing = self._facts.of(message)
        if not standing.needed:
            message.withdraw(Unsent.NOT_NEEDED, now)
            return Settled(taken=False)
        if standing.phone is None:
            self._outcomes.give_up(message, now, Unsent.NOBODY_TO_TELL)
            return Settled(taken=False)
        chosen = self._preferences.of(standing.phone)
        if chosen and message.kind in CAN_BE_STOPPED and message.kind in chosen.stopped:
            message.withdraw(Unsent.STOPPED, now)
            return Settled(taken=False)
        if message.kind in CAN_WAIT and rules.quiet.contain(now):
            morning = rules.quiet.next_moment(now)
            message.wait_until(morning, now)
            send_due(self._outbox, message, morning)
            return Settled(taken=False)
        usual = (chosen.language if chosen else standing.language) or rules.language
        message.language = standing.reads_now_in or usual
        return self._choose(message, standing, standing.phone, rules, now)

    def _choose(
        self,
        message: OutgoingMessage,
        standing: Standing,
        phone: Secret,
        rules: MessageRules,
        now: datetime,
    ) -> ToSend | Later | Settled:
        serving = [name for name, provider in self._providers.items() if provider.serves(phone)]
        routes = self._routes.of(serving)
        step = next_step(message, routes, now, most_sends=rules.most_sends)
        if step.what is Next.GIVE_UP:
            self._outcomes.give_up(message, now)
            return Settled(taken=False)
        if step.what is Next.WAIT or step.provider is None:
            if not message.sends:
                message.found_no_way(now)
            return Later(step.after)
        provider = self._providers[step.provider]
        attempt, text = self._begin(message, standing, phone, provider, rules, now)
        return ToSend(attempt.id, provider, Sms(phone, text, attempt.id))

    def _begin(
        self,
        message: OutgoingMessage,
        standing: Standing,
        phone: Secret,
        provider: SmsProvider,
        rules: MessageRules,
        now: datetime,
    ) -> tuple[Attempt, Secret]:
        said = {**message.fields, **standing.fields, **standing.names}
        if standing.code is not None:
            said["code"] = standing.code.reveal()
        rendered = render(message.kind, message.language, said, rules.zone, standing.numbers)
        is_kept = not (message.holds_a_code or standing.names)
        message.write(rendered.version, rendered.text if is_kept else None)
        whole = [str(parcel_id) for parcel_id in rendered.given_whole]
        warned = [str(parcel_id) for parcel_id in rendered.warned]
        message.fields = {
            **message.fields,
            **standing.fields,
            GIVEN_WHOLE: whole,
            WARNED: warned,
        }
        attempt = message.begin(
            provider.name,
            now,
            named_by_us=not provider.names_attempts_itself,
        )
        return attempt, Secret(rendered.text)

    def finish(self, message_id: UUID, attempt_id: UUID, answer: Answer) -> bool:
        """Whether the provider took it. What it had already reported is applied as well."""
        now = self._context.now()
        message = self._messages.lock(message_id)
        if message is None:
            return False
        before, attempt = message.version, message.attempt(attempt_id)
        named = answer.reference if isinstance(answer, Accepted) else None
        if named is not None and self._messages.is_taken(attempt.provider, named):
            answer = Accepted(None)
        message.answered(attempt_id, answer, now)
        self._judge(attempt.provider, answer, now)
        early = self._early.take(attempt.provider, attempt.reference) if attempt.reference else None
        if early is not None:
            self._outcomes.report(message, attempt_id, early, now)
        elif attempt.status is AttemptStatus.ACCEPTED:
            patience = self._rules.at(now).patience.with_kind(message.kind)
            self._outbox.enqueue(
                REPORT_DUE,
                {"attempt_id": str(attempt_id)},
                subject=Subject("message", message.id),
                available_at=now + patience,
            )
        if message.is_waiting and not message.sends:
            message.found_no_way(now)
        self._messages.save(message, before)
        return attempt.status in {AttemptStatus.ACCEPTED, AttemptStatus.DELIVERED}

    def _judge(self, provider: str, answer: Answer, now: datetime) -> None:
        faulty = isinstance(answer, NoAnswer) or (
            isinstance(answer, Refused) and answer.because.is_the_providers
        )
        if not faulty and not self._routes.of([provider])[0].faults:
            return
        route = self._routes.lock(provider)
        if isinstance(answer, Accepted):
            changed = route.worked()
        elif faulty:
            route.failed(answer.because or Failure.NOT_SAID, now)
            changed = True
        else:
            changed = False
        if changed:
            self._routes.save(route, now)
