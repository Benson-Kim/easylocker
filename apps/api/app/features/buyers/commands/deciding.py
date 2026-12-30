from typing import Literal
from uuid import UUID

from app.features.buyers.commands.refusals import (
    nobody_collects_it,
    not_a_name,
    number_is_changing,
)
from app.features.buyers.commands.throttle import CollectorThrottle
from app.features.buyers.domain.collector import NotANameError, name_as_on_an_id
from app.features.buyers.ports import (
    CodesAgain,
    RefusalReason,
    RefusesParcels,
    TellsRecipients,
    WhatBuyersSee,
    WhatTheySaid,
)
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext

ProvedBy = Literal["phone_check", "own_phone"]
"""`own_phone` is for a channel that runs on the recipient's own line, such as a USSD menu."""


class Deciding:
    """What only whoever holds the recipient's phone may decide, because it can cost them the
    parcel. The caller has made sure of it and says how. The phone hears of each."""

    def __init__(
        self,
        context: RequestContext,
        said: WhatTheySaid,
        seen: WhatBuyersSee,
        parcels: RefusesParcels,
        codes: CodesAgain,
        tells: TellsRecipients,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._said = said
        self._seen = seen
        self._parcels = parcels
        self._codes = codes
        self._tells = tells
        self._audit = audit

    def refuse(self, parcel_id: UUID, reason: RefusalReason, proved_by: ProvedBy) -> None:
        """Before it leaves its seller, or while it waits at a shop. Saying it twice changes
        nothing."""
        said = self._said.lock(parcel_id)
        if self._seen.is_refused(parcel_id):
            return
        self._require_a_settled_number(parcel_id)
        if self._parcels.refuse(parcel_id, reason, proved_by) == "not_sent":
            self._tells.will_not_be_sent(parcel_id)
        said.refused_at = self._context.now()
        self._said.save(said)

    def let_collect(
        self, parcel_id: UUID, typed: str, proved_by: ProvedBy, throttle: CollectorThrottle
    ) -> None:
        try:
            name = name_as_on_an_id(typed)
        except NotANameError:
            raise not_a_name() from None
        said = self._said.lock(parcel_id)
        self._require_a_settled_number(parcel_id)
        if not self._seen.can_be_collected(parcel_id):
            raise nobody_collects_it()
        throttle.count(parcel_id)
        now = self._context.now()
        said.collector_name, said.collector_at, said.collector_gone_at = name, now, None
        self._said.save(said)
        self._tells.other_collector(parcel_id, now)
        self._note("parcel.collector_named", parcel_id, proved_by)

    def _require_a_settled_number(self, parcel_id: UUID) -> None:
        """Who the recipient is is in doubt, so nothing is decided that cannot be undone."""
        if self._seen.number_change(parcel_id) is not None:
            raise number_is_changing()

    def let_nobody_collect(
        self, parcel_id: UUID, proved_by: ProvedBy, throttle: CollectorThrottle
    ) -> None:
        """The one who was named may know the code, so another one takes its place."""
        said = self._said.lock(parcel_id)
        if said.collector_name is None:
            return
        throttle.count(parcel_id)
        said.collector_name, said.collector_gone_at = None, self._context.now()
        said.code_was_replaced = self._codes.replace(parcel_id, "collector_removed")
        self._said.save(said)
        self._note("parcel.collector_removed", parcel_id, proved_by)

    def _note(self, action: str, parcel_id: UUID, proved_by: ProvedBy) -> None:
        facts = {"proved_by": proved_by}
        self._audit.record(AuditRecord(action, Subject("parcel", parcel_id), facts))
