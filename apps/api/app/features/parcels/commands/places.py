from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import Capacity, Locations, ParcelRepository, PlaceClosedError
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class KeptPlace:
    parcel_id: str
    location_id: str
    kept_until: datetime


class PlaceKeeper:
    """Takes a place for a parcel, or says why there is none. The parcel is locked before the
    location."""

    def __init__(self, capacity: Capacity, locations: Locations) -> None:
        self._capacity = capacity
        self._locations = locations

    def keep(self, parcel: Parcel) -> KeptPlace | None:
        """None for a parcel to a door, which needs no place."""
        location_id = parcel.record.destination.location_id
        if location_id is None:
            return None
        try:
            kept_until = self._capacity.reserve(parcel.id, location_id, parcel.record.size)
        except PlaceClosedError:
            raise refusals.location_unavailable(
                self._locations.cards([location_id])[location_id]
            ) from None
        if kept_until is None:
            raise refusals.no_capacity(location_id)
        return KeptPlace(parcel.id, location_id, kept_until)


class SecurePlaceHandler:
    """Takes the place again when the reservation ran out before the parcel came. Harmless while
    the place is still kept."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        keeper: PlaceKeeper,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._keeper = keeper

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.book(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def for_seller(self, parcel_id: UUID) -> KeptPlace:
        parcel = self._parcels.get_owned(self._policy.book(self._context.actor), parcel_id)
        if parcel is None:
            raise refusals.parcel_not_found()
        kept = self.before_handover(parcel)
        if kept is None:
            raise refusals.no_place_to_keep()
        return kept

    def before_handover(self, parcel: Parcel) -> KeptPlace | None:
        """For whoever takes the parcel from its seller, at a drop-off or a collection, before
        the hand-over is applied. The caller has loaded the parcel under its lock."""
        if not parcel.awaits_handover:
            raise refusals.not_possible_in_this_state(parcel.status)
        return self._keeper.keep(parcel)
