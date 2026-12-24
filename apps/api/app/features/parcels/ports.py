"""Proposed. What the command layer will need; the adapters follow with the shared kernel."""

from typing import Protocol

from app.features.parcels.domain.facts import CustodyFacts, PaymentFacts
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import ChosenOption, LegPlan
from app.features.parcels.domain.values import TrackingNumber
from easylocker_rules import CustodyEvent, Holder


class ParcelRepository(Protocol):
    def get(self, parcel_id: str) -> Parcel | None: ...

    def get_for_update(self, parcel_id: str) -> Parcel | None:
        """Locks the parcel row until the unit of work ends."""

    def add(self, parcel: Parcel) -> None:
        """Raises `TrackingNumberTakenError` when the unique index refuses the number."""

    def save(self, parcel: Parcel, *, expected_version: int) -> None:
        """Stores `parcel.version`, which may be several commands past `expected_version`.

        Refuses when the stored version is not `expected_version`.
        """


class TrackingNumberTakenError(Exception):
    pass


class TrackingNumbers(Protocol):
    def next(self) -> TrackingNumber: ...


class Quotes(Protocol):
    def chosen_option(self, quote_id: str, option_id: str, seller_id: str) -> ChosenOption | None:
        """The server's own copy. A client sends ids, never prices."""


class ReturnLegs(Protocol):
    def plan(self, parcel_id: str, holder: Holder) -> LegPlan: ...


class ParcelPayments(Protocol):
    def facts_for(self, parcel_id: str) -> PaymentFacts: ...


class CustodyFactsSource(Protocol):
    def facts_for(self, parcel: Parcel, event: CustodyEvent) -> CustodyFacts:
        """Payments, arrival deadline and capacity, door events and approvers, in one snapshot."""
