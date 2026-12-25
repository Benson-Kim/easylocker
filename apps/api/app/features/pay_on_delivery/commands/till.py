from dataclasses import dataclass, field

from app.features.pay_on_delivery.domain.till import SellerTill, change_snapshot, till_number
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.ports import SellerAdministrators, Tills
from app.shared.errors import Forbidden, StaleVersion
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


@dataclass(frozen=True)
class SetTill:
    """version is 0 when the seller has none yet."""

    number: str = field(repr=False)
    version: int


class TillCommands:
    """Whoever changes the till gets the money of every later booking. So it takes an
    administrator who has just signed in, and every administrator hears of it."""

    def __init__(
        self,
        context: RequestContext,
        policy: PayOnDeliveryPolicy,
        tills: Tills,
        administrators: SellerAdministrators,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._tills = tills
        self._administrators = administrators
        self._audit = audit

    def permit(self) -> None:
        self._policy.change_till(self._context.actor)

    def set(self, command: SetTill, token: Secret | None) -> None:
        """token is the one the person signed in with. The same number again changes nothing.
        Parcels that are already booked keep the payee they were booked with."""
        seller_id = self._policy.change_till(self._context.actor).organisation_id
        if seller_id is None:
            raise Forbidden
        number = till_number(command.number)
        if token is None or not self._administrators.signed_in_recently(token):
            raise Forbidden("Sign in again, then change the till right away.", code="proof_needed")
        now, current = self._context.now(), self._tills.of(seller_id)
        if command.version != (current.version if current else 0):
            raise StaleVersion
        if current is not None and current.number == number:
            return
        before = current.number if current else None
        if current is None:
            till = SellerTill.first(seller_id, number, now)
            self._tills.add(till)
        else:
            till = current
            till.change(number, now)
            self._tills.save(till, command.version)
        self._audit.record(
            AuditRecord(
                "pay_on_delivery.till_set",
                Subject("seller_till", seller_id),
                change_snapshot(before, number),
                version=till.version,
            )
        )
        self._administrators.tell_till_changed(seller_id)
