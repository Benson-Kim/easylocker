from typing import Literal
from uuid import UUID

from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.refusals import parcel_not_found, telling_the_person
from app.features.parcels.domain.facts import RefusalReason
from app.features.parcels.domain.transitions import ALLOWED_STATES
from app.features.parcels.ports import ParcelRepository
from app.shared.request_context import RequestContext

Refused = Literal["not_sent", "goes_back"]


class Refusing:
    """The recipient says themselves that they do not want it, without standing in front of it. The
    caller has made sure that it is the recipient. On the road nobody can act on it: they say it to
    whoever brings the parcel, or at the shop."""

    def __init__(
        self, context: RequestContext, parcels: ParcelRepository, journal: ParcelJournal
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._journal = journal

    def refuse(self, parcel_id: UUID, reason: RefusalReason, proved_by: str) -> Refused:
        parcel = self._parcels.get_for_custody(parcel_id)
        if parcel is None:
            raise parcel_not_found()
        now = self._context.now()
        is_unsent = parcel.status in ALLOWED_STATES["recipient_refuse"]
        with telling_the_person():
            if is_unsent:
                parcel.recipient_refuse(now)
            else:
                parcel.refuse(reason, now, by_recipient=True)
        self._parcels.save(parcel)
        facts: dict[str, str | None] = {"proved_by": proved_by, "reason": reason}
        self._journal.record("parcel.refused_by_recipient", parcel, facts=facts)
        return "not_sent" if is_unsent else "goes_back"
