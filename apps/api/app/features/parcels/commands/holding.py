from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.parcels.commands.deadlines import WAITING
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.events import PARCEL_CHANGED, PLACE_NEWS
from app.features.parcels.ports import ParcelRepository
from app.shared.ports import Outbox, Subject
from app.shared.request_context import RequestContext

AT_ONCE = 100


@dataclass(frozen=True)
class HoldNews:
    """is_over: it goes on, and the time since then is given back."""

    since: datetime
    is_over: bool
    came_to: UUID | None


class ParcelsOnHold:
    """Brings the news of a hold to the parcels it covers, some at a time. The hold itself stops
    them from the moment it is written, so nothing depends on how fast this goes."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        journal: ParcelJournal,
        outbox: Outbox,
        covered: Callable[[UUID | None, int], Sequence[UUID]],
        counts_until: Callable[[UUID], datetime | None],
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._journal = journal
        self._outbox = outbox
        self._covered = covered
        self._counts_until = counts_until

    def tell_some(self, news: HoldNews) -> UUID | None:
        """The last one it came to. None when there was nobody left."""
        last = None
        for parcel_id in self._covered(news.came_to, AT_ONCE):
            self._tell(parcel_id, news)
            last = parcel_id
        return last

    def _tell(self, parcel_id: UUID, news: HoldNews) -> None:
        subject = Subject("parcel", parcel_id)
        parcel = self._parcels.get_for_custody(parcel_id)
        if parcel is None:
            return
        waits = parcel.status in WAITING
        if news.is_over:
            until = self._counts_until(parcel_id)
            now = self._context.now()
            if waits and until and parcel.give_back_time(news.since, until, now):
                self._parcels.save(parcel)
                self._journal.record("parcel.time_given_back", parcel)
            else:
                self._outbox.enqueue(PARCEL_CHANGED, {}, subject=subject)
        if waits:
            self._outbox.enqueue(PLACE_NEWS, {"is_back": news.is_over}, subject=subject)
