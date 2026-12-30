from datetime import timedelta
from uuid import UUID

from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.domain.errors import GuardRefusedError
from app.features.parcels.domain.facts import ExpiryCheck, FeeSettlement
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.ports import (
    CodeStandings,
    LocationCard,
    Locations,
    Outages,
    ParcelRepository,
    PaymentStandings,
)
from app.shared.request_context import RequestContext
from easylocker_rules.custody import TERMINAL_STATES

WAITING = ("AT_POINT", "IN_LOCKER")
OUT_OF_ORDER = ("FAULT", "SUSPENDED")
"""Nobody can rely on collecting from a location in one of these states."""

STANDS_STILL = ("OFFLINE", *OUT_OF_ORDER)


class HeldParcel:
    """A parcel under its lock, for a feature that makes the recipient wait. The caller has
    authorised itself. Each change saves and records itself."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        journal: ParcelJournal,
        parcel: Parcel,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._journal = journal
        self._parcel = parcel

    @property
    def has_ended(self) -> bool:
        return self._parcel.status in TERMINAL_STATES

    @property
    def ended_without_delivery(self) -> bool:
        return self.has_ended and self._parcel.status != "DELIVERED"

    def pause_deadline(self) -> bool:
        """False when nobody has to collect the parcel by a certain time, or that time stands
        still already."""
        if not self._parcel.may_pause_deadline:
            return False
        self._parcel.pause_deadline(self._context.now())
        self._save("parcel.deadline_paused")
        return True

    def resume_deadline(self) -> None:
        """Harmless when it is not paused."""
        if self._parcel.deadline_is_paused:
            self._parcel.resume_deadline(self._context.now())
            self._save("parcel.deadline_resumed")

    def confirm_fee(self, settlement: FeeSettlement) -> bool:
        """Lets it travel. Harmless when it does already. False when it ended before it left."""
        if self._parcel.status == "CANCELLED":
            return False
        if self._parcel.status == "BOOKED":
            self._parcel.confirm_fee(settlement, self._context.now())
            self._save("parcel.fee_confirmed")
        return True

    def leave_time_to_collect(self, at_least: timedelta) -> None:
        """Harmless when more is left, or when nobody has to collect it."""
        now, record = self._context.now(), self._parcel.record
        if record.status not in WAITING or record.pickup_deadline is None:
            return
        if record.pickup_deadline + record.deadline_paused < now + at_least:
            self._parcel.leave_time_to_collect(now + at_least, now)
            self._save("parcel.time_to_collect_left")

    def _save(self, action: str) -> None:
        self._parcels.save(self._parcel)
        self._journal.record(action, self._parcel)


class Expiring:
    """The time to collect ran out. From then on the parcel can go back."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        locations: Locations,
        payments: PaymentStandings,
        codes: CodeStandings,
        outages: Outages,
        journal: ParcelJournal,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._locations = locations
        self._payments = payments
        self._codes = codes
        self._outages = outages
        self._journal = journal

    def expire(self, parcel_id: UUID) -> bool:
        """False when it is not due after all, or something holds its time still."""
        parcel = self._parcels.get_for_custody(parcel_id)
        if parcel is None or parcel.status not in WAITING:
            return False
        place = parcel.record.destination.location_id
        card = self._locations.cards([place]).get(place) if place else None
        if card is None or self._stands_still(card):
            return False
        waits = self._payments.waits_for_answer(parcel_id) or self._codes.holds_time_still(
            parcel_id
        )
        check = ExpiryCheck(timedelta(0), timedelta(0), answer_awaited=waits)
        try:
            parcel.expire(check, self._context.now())
        except GuardRefusedError:
            return False
        self._parcels.save(parcel)
        self._journal.record("parcel.expired", parcel)
        return True

    def _stands_still(self, card: LocationCard) -> bool:
        """Until the parcel was given back the time that the place could not be relied on."""
        return card.status in STANDS_STILL or self._outages.is_owed(UUID(card.id))
