"""The one place that decides who answers what the parcels feature asks of other features. Swap a
stand-in for the real adapter here."""

from functools import lru_cache
from typing import Any, NoReturn
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.identity.adapters.repositories import SqlOrganisations
from app.features.parcels.fakes import FakePartners
from app.features.parcels.wiring import ParcelPartners
from app.shared.errors import Unavailable
from app.shared.scope import Scope
from app.shared.settings import DatabaseSettings


class RegisteredSellers:
    def __init__(self, session: Session) -> None:
        self._organisations = SqlOrganisations(session)

    def status(self, organisation_id: UUID) -> str | None:
        found = self._organisations.find(Scope.organisation(organisation_id), organisation_id)
        return found.status.value if found else None


def _always(partner: Any) -> Any:
    return lambda session: partner


def _not_connected(session: Session) -> NoReturn:
    raise Unavailable("Parcels are not available here yet.")


def stand_ins(fakes: FakePartners) -> ParcelPartners:
    return ParcelPartners(
        quotes=_always(fakes.quotes),
        capacity=_always(fakes.capacity),
        locations=_always(fakes.locations),
        standings=_always(fakes.standings),
        parties=_always(fakes.parties),
        return_legs=_always(fakes.return_legs),
        sellers=RegisteredSellers,
    )


NOT_CONNECTED = ParcelPartners(
    quotes=_not_connected,
    capacity=_not_connected,
    locations=_not_connected,
    standings=_not_connected,
    parties=_not_connected,
    return_legs=_not_connected,
    sellers=RegisteredSellers,
)


@lru_cache
def parcel_partners(*, in_development: bool) -> ParcelPartners:
    """Invented prices and places must never reach a real seller, so outside local and test
    environments parcels answer that they are not available."""
    return stand_ins(FakePartners()) if in_development else NOT_CONNECTED


def configured_parcel_partners() -> ParcelPartners:
    settings = DatabaseSettings()
    return parcel_partners(in_development=settings.in_development)
