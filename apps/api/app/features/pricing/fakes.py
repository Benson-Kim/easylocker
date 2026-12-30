from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from app.features.pricing.domain.quoting import (
    AskedOption,
    ChosenAgain,
    Quote,
    QuotedCarrier,
    QuotedPlace,
    QuoteRequest,
    compose,
    expiry,
    pick,
    route_between,
)
from app.features.pricing.domain.rates import Rate
from app.shared.clock import Clock
from app.shared.money import Money

LIABILITY_CAP = Money(Decimal("5000.00"), "KES")


class InMemoryQuotes:
    """ParcelQuotes for tests of other features. It prices with the same rules as the real one."""

    def __init__(
        self,
        clock: Clock,
        rates: Sequence[Rate] = (),
        currency: str = "KES",
        valid_for: timedelta = timedelta(minutes=30),
        hubs: Mapping[str, UUID] | None = None,
    ) -> None:
        self.rates = list(rates)
        self._clock = clock
        self._currency = currency
        self._valid_for = valid_for
        self._hubs = dict(hubs or {})
        self._places: dict[UUID, QuotedPlace] = {}

    def put(self, place: QuotedPlace) -> None:
        self._places[place.id] = place

    def close(self, location_id: UUID) -> None:
        self._places.pop(location_id, None)

    def quote(self, request: QuoteRequest) -> Quote:
        expires_at = expiry(self._clock.now(), self._valid_for)
        return self._priced(request, expires_at)

    def chosen(self, option_id: str) -> ChosenAgain:
        asked = AskedOption.read(option_id, self._clock.now(), self._valid_for)
        request, place = asked.request, self._place(asked.request)
        quote = self._priced(request, asked.expires_at)
        option = pick(quote, asked.service)
        stands = option.id == option_id
        if not stands:
            option = pick(self.quote(request), asked.service)
        to_area = place.area if place else request.to_area or ""
        route = route_between(request.from_area, to_area, self._hubs)
        return ChosenAgain(
            option, stands, asked.total, LIABILITY_CAP, request.from_area, to_area, route
        )

    def _priced(self, request: QuoteRequest, expires_at: datetime) -> Quote:
        place = self._place(request)
        everyone = {
            rate.payee_organisation_id: QuotedCarrier(
                rate.payee_organisation_id, "Haraka Couriers", "CA/NAT/1"
            )
            for rate in self.rates
        }
        return compose(request, place, self.rates, self._hubs, self._currency, expires_at, everyone)

    def _place(self, request: QuoteRequest) -> QuotedPlace | None:
        return self._places.get(request.location_id) if request.location_id else None
