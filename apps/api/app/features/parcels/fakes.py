"""What other features supply, held in memory, for tests of parcels alone."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4, uuid5

from app.features.parcels.domain.facts import Arrival, PayOnDeliveryStatus, VisitRules
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import ChosenOption, LegPlan, PriceLine, RuleVersion
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.values import Destination, Place, parcel_size
from app.features.parcels.ports import (
    Goal,
    LocationCard,
    NewPrice,
    Objection,
    OpeningHours,
    OtherDestinationError,
    OtherPickupAreaError,
    RiderCard,
    SellerRules,
)
from easylocker_rules import ParcelSize

_NAMES = UUID("6f1a3c52-0a51-4f7b-9d44-0f2f7a5d1c10")


def known_id(name: str) -> str:
    """The same id for the same name, every time."""
    return str(uuid5(_NAMES, name))


POINT = known_id("point")
LOCKER = known_id("locker")
HUB = known_id("hub")
CARRIER = known_id("carrier")
HOST = known_id("host")
OPERATOR = known_id("operator")


KEPT_UNTIL = datetime(2100, 1, 1, tzinfo=timezone.utc)
PICKUP_AREA = "Nairobi CBD"


def _hours() -> tuple[OpeningHours, ...]:
    return tuple(OpeningHours(day, "08:00", "18:00") for day in range(6))


class FakeLocations:
    def __init__(self) -> None:
        self.known = {
            POINT: LocationCard(
                POINT, "POINT", "Mama Njeri Shop", "Kilimani", "ACTIVE", True, HOST, _hours()
            ),
            LOCKER: LocationCard(
                LOCKER, "LOCKER", "Yaya Locker", "Hurlingham", "ACTIVE", True, HOST
            ),
            HUB: LocationCard(
                HUB, "HUB", "Nairobi hub", "Industrial Area", "ACTIVE", True, OPERATOR
            ),
        }

    def cards(self, location_ids: Collection[str]) -> Mapping[str, LocationCard]:
        return {key: self.known[key] for key in location_ids if key in self.known}

    def close(self, location_id: str, status: str) -> None:
        self.known[location_id] = replace(
            self.known[location_id], status=status, accepts_parcels=False
        )


@dataclass
class FakeQuotes:
    """Quotes are put here with `offer`. Nobody can book without one."""

    offered: dict[tuple[str, str, str], ChosenOption | NewPrice] = field(default_factory=dict)
    pickup_area: str = PICKUP_AREA

    def chosen_option(
        self,
        quote_id: str,
        option_id: str,
        *,
        seller_organisation_id: str,
        pickup_area: str,
        goal: Goal,
    ) -> ChosenOption | NewPrice | None:
        found = self.offered.get((seller_organisation_id, quote_id, option_id))
        if found is not None and pickup_area != self.pickup_area:
            raise OtherPickupAreaError(self.pickup_area)
        if isinstance(found, ChosenOption) and found.destination != goal.destination:
            raise OtherDestinationError
        return found

    def offer(
        self, seller_id: str, destination: Destination, now: datetime, *, total: int = 250
    ) -> ChosenOption:
        def kes(amount: int) -> Money:
            return Money(Decimal(amount), "KES")

        rule = RuleVersion(known_id("rule"), 1)
        seller, hub = Place("SELLER", seller_id), Place("LOCATION", HUB)
        option = ChosenOption(
            quote_id=str(uuid4()),
            service="NEXT_DAY",
            destination=destination,
            size_limit=parcel_size(600, 400, 400, 20_000),
            expires_at=now + timedelta(hours=1),
            total=kes(total),
            platform_fee=kes(50),
            price_lines=(
                PriceLine("carriage", kes(total - 50), CARRIER, rule),
                PriceLine("platform", kes(50), OPERATOR, rule),
            ),
            legs=(
                LegPlan(str(uuid4()), "COLLECT", seller, hub, kes(100), CARRIER),
                LegPlan(str(uuid4()), "FINAL", hub, destination.place, kes(100), CARRIER),
            ),
        )
        self.offered[seller_id, option.quote_id, "next-day"] = option
        return option

    def reprice(self, seller_id: str, old: ChosenOption, total: int, now: datetime) -> ChosenOption:
        new = self.offer(seller_id, old.destination, now, total=total)
        self.offered[seller_id, old.quote_id, "next-day"] = NewPrice(
            new.quote_id, "next-day", old.total, new.total
        )
        return new


@dataclass
class FakeCapacity:
    room: dict[str, int] = field(default_factory=dict)
    held: dict[str, str] = field(default_factory=dict)

    def reserve(self, parcel_id: str, location_id: str, size: ParcelSize) -> datetime | None:
        taken = sum(1 for held_at in self.held.values() if held_at == location_id)
        if parcel_id not in self.held and taken >= self.room.get(location_id, 1000):
            return None
        self.held[parcel_id] = location_id
        return KEPT_UNTIL

    def holds_place(self, parcel_id: str) -> bool:
        return parcel_id in self.held

    def release(self, parcel_id: str) -> None:
        self.held.pop(parcel_id, None)


@dataclass
class FakeStandings:
    flagged: set[str] = field(default_factory=set)

    def must_prepay(self, phone: str) -> bool:
        return phone in self.flagged


@dataclass
class FakeParties:
    names: dict[str, str] = field(
        default_factory=lambda: {
            CARRIER: "Boda Express",
            HOST: "Njeri Traders",
            OPERATOR: "EasyLocker",
        }
    )
    known_riders: dict[str, RiderCard] = field(default_factory=dict)

    def organisation_names(self, organisation_ids: Collection[str]) -> Mapping[str, str]:
        return {key: self.names[key] for key in organisation_ids if key in self.names}

    def riders(self, rider_ids: Collection[str]) -> Mapping[str, RiderCard]:
        return {key: self.known_riders[key] for key in rider_ids if key in self.known_riders}


class FakeReturnLegs:
    def plan(self, record: ParcelRecord) -> LegPlan:
        holder = record.holder
        start = holder.id if holder.kind == "LOCATION" else HUB
        return LegPlan(
            str(uuid4()),
            "RETURN",
            Place("LOCATION", start),
            Place("SELLER", record.seller_organisation_id),
            Money(Decimal(100), record.price.total.currency),
            CARRIER,
        )


USUAL_RULES = SellerRules(
    bookings_per_person_per_minute=30,
    bookings_per_seller_per_minute=120,
    prepay_refusals_per_day=5,
    parcels_per_day=1000,
    max_declared_value=Decimal("10000.00"),
    staffed_first_parcels=0,
)


@dataclass
class FakeRules:
    """The same rules for every seller. The rule for a seller's first parcels is off."""

    rules: SellerRules = USUAL_RULES

    def of(self, seller_id: UUID | None) -> SellerRules:
        return self.rules

    def limits_version(self, seller_id: UUID) -> int:
        return 0


@dataclass
class FakePayments:
    """Every seller has a till on file, unless it is taken away. Statuses are put here."""

    till: str | None = "55501"
    statuses: dict[UUID, PayOnDeliveryStatus] = field(default_factory=dict)

    def has_payee(self, seller_id: UUID) -> bool:
        return self.till is not None

    def expect(self, record: ParcelRecord) -> None:
        self.statuses[UUID(record.id)] = "EXPECTED"

    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, PayOnDeliveryStatus]:
        return {key: self.statuses[key] for key in parcel_ids if key in self.statuses}

    def is_available(self, seller_id: UUID) -> bool:
        return self.till is not None

    def waits_for_answer(self, parcel_id: UUID) -> bool:
        return self.statuses.get(parcel_id) == "CLAIMED_PAID"

    def was_received(self, parcel_id: UUID) -> bool:
        return self.statuses.get(parcel_id) == "CONFIRMED"


class FakeCodes:
    def holds_time_still(self, parcel_id: UUID) -> bool:
        return False


class NobodyObjects:
    """Every recipient was told, and has let their time pass."""

    def of(self, parcel_id: UUID, refused_at: datetime) -> Objection:
        return Objection("AGREED")


class FakeVisits:
    def visits(self) -> VisitRules:
        return VisitRules(3, timedelta(0))


class FakeArrivals:
    def arrive(self, parcel_id: UUID, location_id: UUID, at: datetime) -> Arrival | None:
        return Arrival(at + timedelta(hours=48), capacity_reserved=True)


@dataclass(frozen=True)
class FakePartners:
    codes: FakeCodes = field(default_factory=FakeCodes)
    visit_rules: FakeVisits = field(default_factory=FakeVisits)
    arrivals: FakeArrivals = field(default_factory=FakeArrivals)
    quotes: FakeQuotes = field(default_factory=FakeQuotes)
    capacity: FakeCapacity = field(default_factory=FakeCapacity)
    locations: FakeLocations = field(default_factory=FakeLocations)
    standings: FakeStandings = field(default_factory=FakeStandings)
    parties: FakeParties = field(default_factory=FakeParties)
    return_legs: FakeReturnLegs = field(default_factory=FakeReturnLegs)
    rules: FakeRules = field(default_factory=FakeRules)
    payments: FakePayments = field(default_factory=FakePayments)
