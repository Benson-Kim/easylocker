from collections.abc import Sequence
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.features.pricing.domain.quoting import ChosenAgain
from app.features.pricing.domain.rate_card import RateCard
from app.features.pricing.domain.rates import CardKind
from app.shared.scope import Scope


class RateCards(Protocol):
    def add(self, card: RateCard) -> None: ...

    def find(self, scope: Scope, card_id: UUID) -> RateCard | None: ...

    def find_locked(self, scope: Scope, card_id: UUID) -> RateCard | None: ...

    def published_after(
        self, organisation_id: UUID, kind: CardKind, moment: datetime
    ) -> Sequence[RateCard]:
        """Locks the published cards of the organisation that are still in force after moment."""

    def save(self, scope: Scope, card: RateCard, expected_version: int) -> None:
        """Raises StaleVersion when it moved on, and Conflict when another card was published for
        the same organisation at the same time."""


class PricingCurrency(Protocol):
    def at(self, now: datetime) -> str: ...


class ParcelQuotes(Protocol):
    """What the parcel feature calls while booking, in its own transaction. See DESIGN.md."""

    def chosen(self, option_id: str) -> ChosenAgain:
        """Prices the choice again and returns it with the breakdown the parcel keeps, and says
        whether it is still what was quoted. Raises Conflict with code quote_expired, or
        quote_changed when it is no longer offered at all, and ValidationFailed for an id that
        is not an option."""
