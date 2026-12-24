"""Proposed. What the command layer will need; the adapters follow with the shared kernel."""

from typing import Protocol

from app.features.parcels.domain.facts import CustodyFacts, PaymentFacts
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import ChosenOption, LegPlan
from app.features.parcels.domain.values import TrackingNumber
from easylocker_rules import CustodyEvent, Holder


class ParcelRepository(Protocol):
    """Remembers the version it loaded, and refuses to save over a newer one."""

    def get_owned(self, parcel_id: str, *, seller_organisation_id: str) -> Parcel | None:
        """Locks the row. None when the parcel is not this seller's, as if it did not exist."""

    def get_for_custody(self, parcel_id: str) -> Parcel | None:
        """Locks the row. For the custody applier and jobs only, which act for no organisation."""

    def add(self, parcel: Parcel) -> None:
        """Raises `TrackingNumberTakenError` when the unique index refuses the number."""

    def save(self, parcel: Parcel) -> None:
        """Stores `parcel.version`, which may be several commands past the loaded one."""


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
    def facts_for(self, parcel_id: str) -> PaymentFacts:
        """Read once per event: the rule and the aggregate must see the same answer."""


class CustodyFactsSource(Protocol):
    def facts_for(
        self, parcel: Parcel, event: CustodyEvent, payments: PaymentFacts
    ) -> CustodyFacts:
        """Adds door events and approvers, and an arrival when `parcel.needs_arrival(event)`."""
