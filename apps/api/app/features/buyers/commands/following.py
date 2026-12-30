from uuid import UUID

from app.features.buyers.commands.entering import OpenVisit
from app.features.buyers.commands.refusals import already_left
from app.features.buyers.commands.throttle import CodeThrottle
from app.features.buyers.domain.code_state import was_just_sent
from app.features.buyers.domain.waiting import said_since
from app.features.buyers.ports import CodesAgain, Denials, WhatBuyersSee, WhatTheySaid
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class Following:
    """What the recipient does about a parcel that was sent to them."""

    def __init__(
        self,
        context: RequestContext,
        said: WhatTheySaid,
        seen: WhatBuyersSee,
        codes: CodesAgain,
        denials: Denials,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._said = said
        self._seen = seen
        self._codes = codes
        self._denials = denials
        self._audit = audit

    def accept(self, opened: OpenVisit) -> None:
        """They know of the parcel. It changes nothing for the parcel itself."""
        if opened.parcel.status not in ("BOOKED", "READY"):
            raise already_left()
        parcel_id = opened.parcel.id
        said = self._said.lock(parcel_id)
        if said_since(said.accepted_at, self._seen.phone_corrected_at(parcel_id)):
            return
        said.accepted_at = self._context.now()
        self._said.save(said)
        self._record("parcel.accepted_by_recipient", opened)

    def ask_for_the_code(self, parcel_id: UUID, throttle: CodeThrottle) -> None:
        """Two presses close together are one, from whichever channel. The caller has let this
        recipient in."""
        now = self._context.now()
        said = self._said.lock(parcel_id)
        if was_just_sent(said.code_asked_at, now):
            return
        self._codes.send_again(parcel_id, lambda: throttle.count(parcel_id))
        said.code_asked_at = now
        self._said.save(said)

    def deny_refusal(self, opened: OpenVisit) -> None:
        self._denials.deny(opened.parcel.id)
        self._record("parcel.refusal_denied_by_recipient", opened)

    def _record(self, action: str, opened: OpenVisit) -> None:
        facts = {"standing": opened.visit.standing.value}
        self._audit.record(AuditRecord(action, Subject("parcel", opened.parcel.id), facts))
