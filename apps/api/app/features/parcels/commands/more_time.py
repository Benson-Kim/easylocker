from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.commands.deadlines import STANDS_STILL, WAITING
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.domain.facts import ExtensionTerms
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.events import MORE_TIME_GIVEN
from app.features.parcels.ports import (
    LocationCard,
    Locations,
    MoreTimeRules,
    Outages,
    ParcelRepository,
)
from app.shared.ports import Outbox, Subject
from app.shared.request_context import RequestContext

AskedBy = Literal["recipient_on_the_page", "recipient_by_phone_menu", "support"]
IN_SERVICE = "ACTIVE"


@dataclass(frozen=True)
class MoreTimeOffer:
    """What would happen. It costs nothing, and each screen says so."""

    last_day: datetime
    new_last_day: datetime
    times_left: int


@dataclass(frozen=True)
class AskForMoreTime:
    """`last_day` is the one on the screen of whoever asks. Pressed twice, it names the same day
    twice, and the second time that day is no longer the last one."""

    parcel_id: UUID
    last_day: datetime
    asked_by: AskedBy


@dataclass(frozen=True)
class MoreTimeGiven:
    """`is_new` is false when the time had moved already and nothing was added."""

    last_day: datetime
    is_new: bool


class MoreTime:
    """More time to collect a parcel that waits at a place. The caller has made sure that the
    recipient asks, or support for them. The parcel is locked from the first look, so the job that
    ends the time comes before or after, and never in between."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        locations: Locations,
        outages: Outages,
        rules: MoreTimeRules,
        journal: ParcelJournal,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._locations = locations
        self._outages = outages
        self._rules = rules
        self._journal = journal
        self._outbox = outbox

    def offer(self, parcel_id: UUID) -> MoreTimeOffer:
        """Raises what give would raise."""
        return self._offer(*self._waiting(parcel_id))

    def give(self, asked: AskForMoreTime) -> MoreTimeGiven:
        parcel, last_day = self._waiting(asked.parcel_id)
        if last_day > asked.last_day:
            return MoreTimeGiven(last_day, is_new=False)
        offer = self._offer(parcel, last_day)
        by = offer.new_last_day - last_day
        parcel.extend_deadline(
            by,
            ExtensionTerms(
                max_extensions=self._rules.times(),
                max_length=by,
                has_space=True,
                paused_for=timedelta(0),
            ),
            self._context.now(),
        )
        self._parcels.save(parcel)
        self._journal.record("parcel.more_time_given", parcel, facts={"asked_by": asked.asked_by})
        self._outbox.enqueue(MORE_TIME_GIVEN, {}, subject=Subject("parcel", asked.parcel_id))
        return MoreTimeGiven(offer.new_last_day, is_new=True)

    def _waiting(self, parcel_id: UUID) -> tuple[Parcel, datetime]:
        parcel = self._parcels.get_for_custody(parcel_id)
        if parcel is None:
            raise refusals.parcel_not_found()
        record = parcel.record
        goes_back = record.route.open_return_leg is not None
        if goes_back or record.status in {"EXPIRED", "RETURNING", "RETURNED"}:
            raise refusals.goes_back_already()
        if record.status not in WAITING or record.pickup_deadline is None:
            raise refusals.not_waiting_for_collection()
        if record.door_refusal is not None:
            raise refusals.recipient_refused_it()
        return parcel, record.pickup_deadline

    def _offer(self, parcel: Parcel, last_day: datetime) -> MoreTimeOffer:
        """Asked for in the last minutes, the time runs from now: the job may not have come yet."""
        parcel_id, place = UUID(parcel.id), self._place_of(parcel)
        if parcel.is_on_hold:
            raise refusals.parcel_on_hold()
        if self._rules.is_in_doubt(parcel_id):
            raise refusals.whereabouts_in_doubt()
        if self._stands_still(parcel, place):
            raise refusals.time_stands_still()
        if place.status != IN_SERVICE:
            raise refusals.place_is_closing()
        times_left = self._rules.times() - parcel.record.deadline_extensions
        if times_left <= 0:
            raise refusals.no_more_time_left()
        location_id = UUID(place.id)
        if not self._rules.has_room(location_id):
            raise refusals.place_needs_the_room()
        start = max(last_day, self._context.now())
        return MoreTimeOffer(last_day, self._rules.last_day(location_id, start), times_left)

    def _place_of(self, parcel: Parcel) -> LocationCard:
        location_id = parcel.record.destination.location_id
        card = self._locations.cards([location_id]).get(location_id) if location_id else None
        if card is None:
            raise refusals.not_waiting_for_collection()
        return card

    def _stands_still(self, parcel: Parcel, place: LocationCard) -> bool:
        """The last day moves by itself then, and none of the extensions is spent on it. What only
        keeps the job away, such as a locked code, moves no day and does not count."""
        return (
            parcel.deadline_is_paused
            or place.status in STANDS_STILL
            or self._outages.is_owed(UUID(place.id))
        )
