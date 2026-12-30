from datetime import timedelta
from uuid import UUID

from app.features.payments.commands.settling import Settling
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptRefused,
    PromptReply,
)
from app.features.payments.ports import Payments, PromptRequest
from app.shared.request_context import RequestContext

STALE_AFTER = timedelta(minutes=3)
"""Whoever asked has left the page by then, and would not know what they are asked to pay."""


class Prompting:
    """Two short transactions around one call. A prompt goes out once, whatever happens."""

    def __init__(self, context: RequestContext, settling: Settling, payments: Payments) -> None:
        self._context = context
        self._settling = settling
        self._payments = payments

    def begin(self, payment_id: UUID) -> PromptRequest | None:
        """None when it was begun before: then nobody knows whether it reached the phone, and it is
        asked about and never sent again."""
        held = self._settling.hold(self._payments.subject_of(payment_id))
        payment = (
            next((one for one in held.payments if one.id == payment_id), None) if held else None
        )
        if held is None or payment is None or payment.prompt_sent_at or not payment.is_open:
            return None
        now, terms = self._context.now(), payment.terms
        payment.begin_prompt(now)
        if now >= payment.created_at + STALE_AFTER:
            refused = payment.note_prompt_reply(PromptRefused(Because.PROVIDER_DOWN), now)
            held.saved(payment, refused.events)
            return None
        held.saved(payment, ())
        return PromptRequest(
            payment.id,
            terms.idempotency_key,
            terms.money,
            terms.method,
            terms.payer_phone,
            terms.account_reference,
        )

    def finish(self, payment_id: UUID, reply: PromptReply) -> None:
        held = self._settling.hold(self._payments.subject_of(payment_id))
        payment = (
            next((one for one in held.payments if one.id == payment_id), None) if held else None
        )
        if held is None or payment is None:
            return
        events = payment.note_prompt_reply(reply, self._context.now()).events
        if isinstance(reply, PromptAccepted):
            earlier = self._payments.unmatched(payment.terms.provider, reply.prompt_reference)
            for event in earlier:
                events += payment.apply_event(event).events
        held.saved(payment, events)
