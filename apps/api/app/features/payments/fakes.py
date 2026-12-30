from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import Enum

from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import (
    PromptAccepted,
    PromptRefused,
    PromptReply,
    PromptUnanswered,
    ProviderEvent,
    QueryAsked,
    StatusAnswer,
    Verdict,
)
from app.features.payments.ports import PromptRequest, RefundRequest, StatusQuery


class Reply(str, Enum):
    ACCEPT = "accept"
    REFUSE = "refuse"
    TIME_OUT = "time_out"


@dataclass(frozen=True)
class Callback:
    """The same verdict twice is a duplicate; different verdicts are separate events."""

    verdict: Verdict
    after: timedelta = timedelta(seconds=5)


@dataclass(frozen=True)
class Script:
    """What the provider will do with one request. No callbacks means the callback is lost.

    `reported_amount` makes a callback lie. `answers_after` makes a query answer later.
    """

    verdict: Verdict = Verdict.PAID
    reply: Reply = Reply.ACCEPT
    callbacks: tuple[Callback, ...] = (Callback(Verdict.PAID),)
    undecided_queries: int = 0
    amount: Money | None = None
    reported_amount: Money | None = None
    query_reports_amount: bool = False
    query_reports_receipt: bool = False
    answers_after: timedelta | None = None


@dataclass
class _Transaction:
    key: str
    reference: str
    money: Money
    script: Script
    requested_at: datetime
    waiting: list[Callback]
    queries: int = 0


@dataclass
class ScriptedPaymentGateway:
    """Follows one script per request, in order, then the default script.

    Like the real provider it does not recognise a repeated request: that is a second prompt.
    """

    now: Callable[[], datetime]
    provider: str = "fake"
    scripts: list[Script] = field(default_factory=list)
    prompts_sent: int = 0
    refunds_sent: int = 0
    _transactions: list[_Transaction] = field(default_factory=list)
    _answers: list[tuple[datetime, StatusAnswer]] = field(default_factory=list)

    def request_prompt(self, request: PromptRequest) -> PromptReply:
        self.prompts_sent += 1
        return self._request(request.idempotency_key, request.money)

    def request_refund(self, request: RefundRequest) -> PromptReply:
        self.refunds_sent += 1
        return self._request(request.idempotency_key, request.money)

    def query_status(self, query: StatusQuery) -> StatusAnswer | QueryAsked:
        transaction = self._find(query)
        answer = self._answer(query, transaction)
        if transaction is None or transaction.script.answers_after is None:
            return answer
        arrives = self.now() + transaction.script.answers_after
        self._answers.append((arrives, replace(answer, answered_at=arrives)))
        return QueryAsked()

    def due_callbacks(self) -> list[ProviderEvent]:
        """Every callback whose time has come, soonest first, each handed over once."""
        now = self.now()
        due: list[tuple[datetime, ProviderEvent]] = []
        for transaction in self._transactions:
            for callback in list(transaction.waiting):
                arrives = transaction.requested_at + callback.after
                if arrives <= now:
                    transaction.waiting.remove(callback)
                    due.append((arrives, self._event(transaction, callback.verdict, arrives)))
        return [event for _, event in sorted(due, key=lambda item: item[0])]

    def due_answers(self) -> list[StatusAnswer]:
        """Every later answer whose time has come, each handed over once."""
        now = self.now()
        due = [answer for arrives, answer in self._answers if arrives <= now]
        self._answers = [item for item in self._answers if item[0] > now]
        return due

    def _find(self, query: StatusQuery) -> _Transaction | None:
        for transaction in self._transactions:
            if query.prompt_reference in (None, transaction.reference) and (
                transaction.key == query.idempotency_key
            ):
                return transaction
        return None

    def _answer(self, query: StatusQuery, transaction: _Transaction | None) -> StatusAnswer:
        undecided = StatusAnswer(
            query.query_id, query.payment_id, self.provider, Verdict.UNDECIDED, self.now()
        )
        if transaction is None or transaction.script.reply is Reply.REFUSE:
            return undecided
        script = transaction.script
        transaction.queries += 1
        if transaction.queries <= script.undecided_queries:
            return undecided
        paid = script.verdict is Verdict.PAID
        return replace(
            undecided,
            verdict=script.verdict,
            prompt_reference=transaction.reference,
            amount=transaction.money if paid and script.query_reports_amount else None,
            receipt=self._receipt(transaction) if paid and script.query_reports_receipt else None,
        )

    def _request(self, key: str, money: Money) -> PromptReply:
        script = self.scripts.pop(0) if self.scripts else Script()
        transaction = _Transaction(
            key,
            f"prompt-{len(self._transactions) + 1}",
            script.amount or money,
            script,
            self.now(),
            [] if script.reply is Reply.REFUSE else list(script.callbacks),
        )
        self._transactions.append(transaction)
        if script.reply is Reply.REFUSE:
            return PromptRefused()
        if script.reply is Reply.TIME_OUT:
            return PromptUnanswered()
        return PromptAccepted(transaction.reference)

    def _event(self, transaction: _Transaction, verdict: Verdict, at: datetime) -> ProviderEvent:
        paid = verdict is Verdict.PAID
        return ProviderEvent(
            provider=self.provider,
            prompt_reference=transaction.reference,
            verdict=verdict,
            received_at=at,
            amount=(transaction.script.reported_amount or transaction.money) if paid else None,
            receipt=self._receipt(transaction) if paid else None,
        )

    def _receipt(self, transaction: _Transaction) -> str:
        return f"receipt-{transaction.reference}"
