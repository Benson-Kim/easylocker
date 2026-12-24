from datetime import datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.parcels.commands import refusals
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.values import Destination
from app.features.parcels.ports import Locations, ParcelRepository, SellerRules


class NewSellerLimits:
    """Call hold first. Until the transaction ends no other booking of the seller can change what
    is counted here."""

    def __init__(self, parcels: ParcelRepository, zone: ZoneInfo) -> None:
        self._parcels = parcels
        self._zone = zone

    def hold(self, seller_id: UUID) -> None:
        self._parcels.hold_bookings_of(seller_id)

    def require_room_today(self, seller_id: UUID, rules: SellerRules, now: datetime) -> None:
        today = datetime.combine(now.astimezone(self._zone).date(), time(), self._zone)
        booked = self._parcels.booked_since(seller_id, today)
        if booked >= rules.parcels_per_day:
            tomorrow = today + timedelta(days=1)
            raise refusals.daily_parcel_limit(rules.parcels_per_day, booked, tomorrow)

    def require_allowed_value(
        self, declared: Money | None, rules: SellerRules, currency: str
    ) -> None:
        """An undeclared value would pass any maximum, so it is asked for."""
        maximum = Money(rules.max_declared_value, currency)
        if declared is None:
            raise refusals.declared_value_needed(maximum)
        if declared.amount > maximum.amount:
            raise refusals.declared_value_too_high(maximum)


class FirstParcels:
    """Counts parcels that were handed over, not booked: otherwise a seller could book and
    cancel a few and never show one."""

    def __init__(self, parcels: ParcelRepository, locations: Locations) -> None:
        self._parcels = parcels
        self._locations = locations

    def need_contents_seen(
        self,
        seller_id: UUID,
        rules: SellerRules,
        destination: Destination,
        drop_off_location_id: str | None,
    ) -> bool:
        first = rules.staffed_first_parcels
        handed_over = self._parcels.handed_over(seller_id, up_to=first) if first else 0
        if handed_over >= first:
            return False
        if destination.kind != "POINT" and drop_off_location_id is None:
            raise refusals.staffed_point_needed(first, handed_over)
        return True

    def require_open_point(self, location_id: str) -> None:
        location = self._locations.cards([location_id]).get(location_id)
        if location is None or location.serves_as != "POINT":
            raise refusals.drop_off_not_found()
        if not location.accepts_parcels:
            raise refusals.drop_off_unavailable(location)
