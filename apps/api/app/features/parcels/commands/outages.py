from collections.abc import Callable, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.features.parcels.commands.deadlines import OUT_OF_ORDER, WAITING
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.events import PLACE_NEWS
from app.features.parcels.ports import Locations, Outages, ParcelRepository, PlaceNews
from app.shared.ports import Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


@dataclass(frozen=True)
class WaitingThere:
    """The parcels that wait for their recipients at a location."""

    of: Callable[[UUID], Sequence[UUID]]


class PlaceOutages:
    """A location could not be relied on for a while. The recipients of the parcels there lose no
    time by it."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        waiting: WaitingThere,
        outages: Outages,
        journal: ParcelJournal,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._waiting = waiting
        self._outages = outages
        self._journal = journal
        self._outbox = outbox

    def began(self, location_id: UUID) -> None:
        for parcel_id in self._waiting.of(location_id):
            self._tell(parcel_id, is_back=False)

    def ended(self, location_id: UUID, outage_id: UUID) -> None:
        """All of its parcels in one transaction, so that none is given the time twice."""
        outage = self._outages.take(outage_id)
        if outage is None:
            return
        now = self._context.now()
        for parcel_id in self._waiting.of(location_id):
            parcel = self._parcels.get_for_custody(parcel_id)
            if parcel is None or parcel.status not in WAITING:
                continue
            if parcel.give_back_time(outage.since, outage.until, now):
                self._parcels.save(parcel)
                self._journal.record("parcel.time_given_back", parcel)
            if outage.people_were_told:
                self._tell(parcel_id, is_back=True)
        self._outages.settle(outage_id, now)

    def _tell(self, parcel_id: UUID, *, is_back: bool) -> None:
        subject = Subject("parcel", parcel_id)
        self._outbox.enqueue(PLACE_NEWS, {"is_back": is_back}, subject=subject)


def news_for_recipient(
    parcels: ParcelRepository, locations: Locations, parcel_id: UUID, *, is_back: bool
) -> PlaceNews | None:
    """None when it is no longer true, or when the parcel does not wait there any more. A parcel
    on hold is told about in the same words as a place that is out of order: why it does not move is
    nobody's business but ours."""
    parcel = parcels.get_for_custody(parcel_id)
    if parcel is None or parcel.status not in WAITING:
        return None
    record = parcel.record
    place = record.destination.location_id
    card = locations.cards([place]).get(place) if place else None
    if card is None or record.pickup_deadline is None:
        return None
    if is_back == (card.status in OUT_OF_ORDER or parcel.is_on_hold):
        return None
    return PlaceNews(
        parcel_id=parcel_id,
        tracking_number=record.tracking_number.value,
        phone=Secret(record.recipient.phone.e164),
        place=card.name,
        collect_by=record.pickup_deadline if is_back else None,
    )
