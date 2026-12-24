from collections.abc import Sequence
from datetime import timedelta
from uuid import UUID

from app.features.pricing.domain.quoting import (
    Quote,
    QuotedOption,
    QuotedPlace,
    QuoteRequest,
    compose,
    expiry,
    expiry_of,
    pick,
)
from app.features.pricing.domain.rates import Rate
from app.shared.clock import Clock


class InMemoryQuotes:
    """ParcelQuotes for tests of other features. It prices with the same rules as the real one."""

    def __init__(
        self,
        clock: Clock,
        rates: Sequence[Rate] = (),
        currency: str = "KES",
        valid_for: timedelta = timedelta(minutes=30),
    ) -> None:
        self.rates = list(rates)
        self._clock = clock
        self._currency = currency
        self._valid_for = valid_for
        self._places: dict[UUID, QuotedPlace] = {}

    def put(self, place: QuotedPlace) -> None:
        self._places[place.id] = place

    def close(self, location_id: UUID) -> None:
        self._places.pop(location_id, None)

    def quote(self, request: QuoteRequest) -> Quote:
        expires_at = expiry(self._clock.now(), self._valid_for)
        return compose(request, self._place(request), self.rates, self._currency, expires_at)

    def chosen(self, request: QuoteRequest, option_id: str) -> QuotedOption:
        expires_at = expiry_of(option_id, self._clock.now(), self._valid_for)
        quote = compose(request, self._place(request), self.rates, self._currency, expires_at)
        return pick(quote, option_id)

    def _place(self, request: QuoteRequest) -> QuotedPlace | None:
        return self._places.get(request.location_id) if request.location_id else None
