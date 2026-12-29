from collections.abc import Callable
from datetime import datetime, timedelta
from uuid import UUID

from app.features.parcels.events import PARCEL_CANCELLED
from app.features.payments.events import (
    FEE_SETTLED,
    PROMPT_DUE,
    QUERY_DUE,
    REFUND_DUE,
    SWEEP_DUE,
)
from app.features.payments.ports import PaymentProvider
from app.features.payments.wiring import (
    ConfirmFee,
    ask_provider,
    fee_settled,
    refund_cancelled,
    send_prompt,
    send_refund,
    sweep_list,
)
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.retry import RetryPolicy

FOR_ONE_PAYMENT = timedelta(seconds=30)
PROMPTS_TRIED_FOR = timedelta(minutes=5)


def payment_consumers(
    provider: Callable[[], PaymentProvider], confirm: ConfirmFee
) -> list[Consumer]:
    def prompt(message: Message, work: Work) -> None:
        send_prompt(work, provider(), _subject(message))

    def ask(message: Message, work: Work) -> None:
        ask_provider(work, provider(), _subject(message))

    def settled(message: Message, work: Work) -> None:
        payment_id = UUID(message.payload["payment_id"])
        with work.unit_of_work() as uow:
            fee_settled(uow, _subject(message), payment_id, confirm, can_send=provider().can_refund)

    def cancelled(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            refund_cancelled(uow, _subject(message), can_send=provider().can_refund)

    def refund(message: Message, work: Work) -> None:
        send_refund(work, provider(), _subject(message))

    def sweep(message: Message, work: Work) -> None:
        since = datetime.fromisoformat(message.payload["since"])
        sweep_list(work, provider(), _subject(message), since)

    return [
        Consumer(
            "payments.prompt",
            (PROMPT_DUE,),
            prompt,
            lane=Lane.PAYMENT,
            retry=RetryPolicy(give_up_after=PROMPTS_TRIED_FOR),
            timeout=FOR_ONE_PAYMENT,
            prepare=provider,
        ),
        Consumer(
            "payments.query",
            (QUERY_DUE,),
            ask,
            lane=Lane.PAYMENT,
            timeout=FOR_ONE_PAYMENT,
            prepare=provider,
        ),
        Consumer(
            "payments.sweep",
            (SWEEP_DUE,),
            sweep,
            lane=Lane.BULK,
            timeout=FOR_ONE_PAYMENT,
            prepare=provider,
        ),
        Consumer(
            "payments.refund",
            (REFUND_DUE,),
            refund,
            lane=Lane.PAYMENT,
            timeout=FOR_ONE_PAYMENT,
            prepare=provider,
        ),
        Consumer("payments.fee_settled", (FEE_SETTLED,), settled, prepare=provider),
        Consumer("payments.refund_cancelled", (PARCEL_CANCELLED,), cancelled, prepare=provider),
    ]


def _subject(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names nothing")
    return message.subject.id
