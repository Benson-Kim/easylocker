from collections.abc import Sequence
from datetime import timedelta
from uuid import UUID

from app.features.pricing.domain.quoting import (
    AskedOption,
    ChosenAgain,
    Quote,
    QuotedPlace,
    QuoteRequest,
    compose,
    expiry,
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

    def chosen(self, option_id: str) -> ChosenAgain:
        asked = AskedOption.read(option_id, self._clock.now(), self._valid_for)
        request, place = asked.request, self._place(asked.request)
        quote = compose(request, place, self.rates, self._currency, asked.expires_at)
        option = pick(quote, asked.service)
        stands = option.id == option_id
        if not stands:
            option = pick(self.quote(request), asked.service)
        to_area = place.area if place else request.to_area or ""
        return ChosenAgain(option, stands, asked.total, request.from_area, to_area)

    def _place(self, request: QuoteRequest) -> QuotedPlace | None:
        return self._places.get(request.location_id) if request.location_id else None
