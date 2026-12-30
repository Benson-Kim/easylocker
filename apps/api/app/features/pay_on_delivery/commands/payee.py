from dataclasses import dataclass, field

from app.features.pay_on_delivery.domain.payee import (
    Payee,
    PayeeKind,
    SellerPayee,
    change_snapshot,
)
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.ports import Payees, SellerAdministrators
from app.shared.errors import Forbidden, StaleVersion
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


@dataclass(frozen=True)
class SetPayee:
    """version is 0 when the seller has none yet."""

    kind: PayeeKind
    number: str = field(repr=False)
    registered_name: str | None = field(repr=False)
    is_pochi: bool
    version: int

    def payee(self) -> Payee:
        if self.kind is PayeeKind.POCHI:
            return Payee.pochi(self.number, self.registered_name, declared=self.is_pochi)
        return Payee.till(self.number, self.registered_name)


class PayeeCommands:
    """Whoever changes the payee gets the money of every later booking. So it takes an
    administrator who has just signed in, and every administrator hears of it."""

    def __init__(
        self,
        context: RequestContext,
        policy: PayOnDeliveryPolicy,
        payees: Payees,
        administrators: SellerAdministrators,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._payees = payees
        self._administrators = administrators
        self._audit = audit

    def permit(self) -> None:
        self._policy.change_till(self._context.actor)

    def set(self, command: SetPayee, token: Secret | None) -> None:
        """token is the one the person signed in with. The same payee again changes nothing.
        Parcels that are already booked keep the payee they were booked with."""
        seller_id = self._policy.change_till(self._context.actor).organisation_id
        if seller_id is None:
            raise Forbidden
        payee = command.payee()
        if token is None or not self._administrators.signed_in_recently(token):
            raise Forbidden(
                "Sign in again, then change where buyers pay right away.", code="proof_needed"
            )
        now, current = self._context.now(), self._payees.of(seller_id)
        if command.version != (current.version if current else 0):
            raise StaleVersion
        if current is not None and current.payee == payee:
            return
        before = current.payee if current else None
        if current is None:
            chosen = SellerPayee.first(seller_id, payee, now)
            self._payees.add(chosen)
        else:
            chosen = current
            chosen.change(payee, now)
            self._payees.save(chosen, command.version)
        self._audit.record(
            AuditRecord(
                "pay_on_delivery.till_set",
                Subject("seller_till", seller_id),
                change_snapshot(before, payee),
                version=chosen.version,
            )
        )
        self._administrators.tell_till_changed(seller_id)
