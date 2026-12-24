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
    """What the provider will do with one request. No callbacks means the callback is lost."""

    verdict: Verdict = Verdict.PAID
    reply: Reply = Reply.ACCEPT
    callbacks: tuple[Callback, ...] = (Callback(Verdict.PAID),)
    undecided_queries: int = 0
    amount: Money | None = None
    query_reports_amount: bool = True


@dataclass
class _Transaction:
    reference: str
    money: Money
    script: Script
    requested_at: datetime
    waiting: list[Callback]
    queries: int = 0


@dataclass
class ScriptedPaymentGateway:
    """Follows one script per new request, in order, then the default script."""

    now: Callable[[], datetime]
    provider: str = "fake"
    scripts: list[Script] = field(default_factory=list)
    prompts_sent: int = 0
    refunds_sent: int = 0
    _transactions: dict[str, _Transaction] = field(default_factory=dict)

    def request_prompt(self, request: PromptRequest) -> PromptReply:
        if request.idempotency_key not in self._transactions:
            self.prompts_sent += 1
        return self._request(request.idempotency_key, request.money)

    def request_refund(self, request: RefundRequest) -> PromptReply:
        if request.idempotency_key not in self._transactions:
            self.refunds_sent += 1
        return self._request(request.idempotency_key, request.money)

    def query_status(self, query: StatusQuery) -> StatusAnswer:
        undecided = StatusAnswer(self.provider, Verdict.UNDECIDED, self.now())
        transaction = self._transactions.get(query.idempotency_key)
        if transaction is None or transaction.script.reply is Reply.REFUSE:
            return undecided
        transaction.queries += 1
        if transaction.queries <= transaction.script.undecided_queries:
            return undecided
        paid = transaction.script.verdict is Verdict.PAID
        return replace(
            undecided,
            verdict=transaction.script.verdict,
            prompt_reference=transaction.reference,
            amount=transaction.money if paid and transaction.script.query_reports_amount else None,
            receipt=f"receipt-{transaction.reference}" if paid else None,
        )

    def due_callbacks(self) -> list[ProviderEvent]:
        """Every callback whose time has come, soonest first, each handed over once."""
        now = self.now()
        due: list[tuple[datetime, ProviderEvent]] = []
        for transaction in self._transactions.values():
            for callback in list(transaction.waiting):
                arrives = transaction.requested_at + callback.after
                if arrives <= now:
                    transaction.waiting.remove(callback)
                    due.append((arrives, self._event(transaction, callback.verdict, arrives)))
        return [event for _, event in sorted(due, key=lambda item: item[0])]

    def _request(self, key: str, money: Money) -> PromptReply:
        transaction = self._transactions.get(key)
        if transaction is None:
            script = self.scripts.pop(0) if self.scripts else Script()
            refused = script.reply is Reply.REFUSE
            transaction = _Transaction(
                f"prompt-{len(self._transactions) + 1}",
                script.amount or money,
                script,
                self.now(),
                [] if refused else list(script.callbacks),
            )
            self._transactions[key] = transaction
        if transaction.script.reply is Reply.REFUSE:
            return PromptRefused()
        if transaction.script.reply is Reply.TIME_OUT:
            return PromptUnanswered()
        return PromptAccepted(transaction.reference)

    def _event(self, transaction: _Transaction, verdict: Verdict, at: datetime) -> ProviderEvent:
        paid = verdict is Verdict.PAID
        return ProviderEvent(
            event_id=f"{transaction.reference}:{verdict.value}",
            provider=self.provider,
            prompt_reference=transaction.reference,
            verdict=verdict,
            received_at=at,
            amount=transaction.money if paid else None,
            receipt=f"receipt-{transaction.reference}" if paid else None,
        )
