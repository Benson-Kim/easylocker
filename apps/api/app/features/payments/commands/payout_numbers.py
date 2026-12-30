from dataclasses import dataclass, field
from datetime import timedelta
from uuid import uuid4

from app.features.payments.commands import refusals
from app.features.payments.domain.payout import PayoutNumber
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import PayoutNumbers, SellerAdministrators
from app.shared.errors import StaleVersion
from app.shared.fresh import require_fresh_sign_in
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext

JUST_NOW = timedelta(minutes=15)
NAME_LENGTH = range(3, 61)
SHOWN = 2


@dataclass(frozen=True)
class SetPayoutNumber:
    """`version` is that of the number it replaces, or 0. `phone` is in the form +2547…"""

    phone: str = field(repr=False)
    registered_name: str = field(repr=False)
    version: int


class PayoutNumberCommands:
    """Whoever changes this number gets what we owe the seller. So it takes an administrator who has
    just signed in, every administrator hears of it, the old one is kept, and the new one waits."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        numbers: PayoutNumbers,
        administrators: SellerAdministrators,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._numbers = numbers
        self._administrators = administrators
        self._audit = audit

    def permit(self) -> None:
        self._policy.set_payout_number(self._context.actor)

    def set(self, command: SetPayoutNumber) -> None:
        """The same number and name again change nothing, and start no new waiting."""
        seller_id = self._policy.set_payout_number(self._context.actor)
        name = _name(command.registered_name)
        require_fresh_sign_in(self._context, JUST_NOW)
        now, current = self._context.now(), self._numbers.lock_current(seller_id)
        if command.version != (current.version if current else 0):
            raise StaleVersion
        if current and (current.phone, current.registered_name) == (command.phone, name):
            return
        fresh = PayoutNumber(
            uuid4(),
            seller_id,
            command.version + 1,
            command.phone,
            name,
            self._context.actor.id,
            now,
        )
        self._numbers.replace(fresh)
        before = current.phone[-SHOWN:] if current else None
        facts = {"ends_in": fresh.phone[-SHOWN:], "before_ends_in": before}
        subject = Subject("payout_number", fresh.id)
        self._audit.record(AuditRecord("payout_number.set", subject, facts, version=fresh.version))
        self._administrators.tell_payout_number_changed(seller_id)


def _name(typed: str) -> str:
    name = " ".join(typed.split())
    has_a_number = sum(letter.isdigit() for letter in name) > SHOWN
    if (
        len(name) not in NAME_LENGTH
        or not name.isprintable()
        or not name[0].isalpha()
        or has_a_number
    ):
        raise refusals.not_a_name()
    return name
