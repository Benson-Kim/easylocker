from collections.abc import Sequence
from uuid import UUID

from app.features.payments.commands.checking import Checking
from app.features.payments.commands.hearing import Hearing
from app.features.payments.ports import Listed, ReceivedMoney, Sweep, Sweeps, Transfer
from app.shared.ports import Outbox, Subject, Topic
from app.shared.request_context import RequestContext


class Sweeping:
    """Reads the provider's own list again and again. It finds the money that no callback told us
    of, and it is what we believe when a callback says something else."""

    def __init__(
        self,
        context: RequestContext,
        sweeps: Sweeps,
        received: ReceivedMoney,
        hearing: Hearing,
        checking: Checking,
    ) -> None:
        self._context = context
        self._sweeps = sweeps
        self._received = received
        self._hearing = hearing
        self._checking = checking

    def begin(self, provider: str, outbox: Outbox, due: Topic) -> Sweep | None:
        sweep = self._sweeps.begin(provider, self._context.now())
        if sweep is not None:
            payload = {"since": sweep.since.isoformat()}
            outbox.enqueue(due, payload, subject=Subject("provider_sweep", sweep.id))
        return sweep

    def take(self, sweep_id: UUID, lines: Sequence[Listed]) -> int:
        new = self._received.listed(lines)
        self._sweeps.finish(sweep_id, len(lines), new, self._context.now())
        return new

    def fail(self, sweep_id: UUID) -> None:
        self._sweeps.fail(sweep_id, self._context.now())

    def place(self, received_id: UUID) -> bool:
        """Gives it to the payment or the bill it names. False when a person has to look."""
        money = self._received.lock(received_id)
        if money is None:
            return True
        if money.payment_id is not None or money.ended_at is not None:
            self._received.looked_at(received_id, money.payment_id)
            if money.payment_id is not None and money.ended_at is None:
                self._checking.listed(money.payment_id, money.money, money.receipt)
            return True
        payment_id = self._received.belongs_to(money.provider, money.receipt, money.typed)
        if payment_id is None:
            now = self._context.now()
            transfer = Transfer(money.provider, money.receipt, money.money, money.typed, now)
            if self._hearing.transfer_came(transfer):
                payment_id = self._received.belongs_to(money.provider, money.receipt, money.typed)
        self._received.looked_at(received_id, payment_id)
        if payment_id is not None:
            self._checking.listed(payment_id, money.money, money.receipt)
        return payment_id is not None
