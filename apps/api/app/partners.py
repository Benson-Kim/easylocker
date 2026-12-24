"""The one place that decides who answers what the parcels and custody features ask of other
features. Swap a stand-in for the real adapter here."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any, NoReturn
from uuid import UUID

from sqlalchemy.orm import Session

from app.custody_parcels import ParcelFacts, ParcelsForCustody
from app.features.custody.fakes import FakeCustodyPartners
from app.features.custody.wiring import CustodyPartners
from app.features.identity.adapters.repositories import SqlMemberships, SqlOrganisations
from app.features.parcels.domain.facts import Arrival, PaymentFacts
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


class StaffApprovers:
    """People with an active membership in the operator's organisation."""

    def __init__(self, session: Session) -> None:
        self._memberships = SqlMemberships(session)

    def are_staff(self, person_ids: tuple[str, ...], organisation_id: str) -> bool:
        operator = UUID(organisation_id)
        return all(self._memberships.is_active_in(UUID(person), operator) for person in person_ids)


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


class SettledPayments:
    """Every fee is paid, until payments are stored."""

    def facts_for(self, parcel_id: str) -> PaymentFacts:
        return PaymentFacts(
            platform_fee_settled=True, release_fee_outstanding=False, pay_on_delivery="WAIVED"
        )


@dataclass
class RoomyPlaces:
    """Every place has room, and keeps a parcel for three days."""

    held: dict[UUID, UUID] = field(default_factory=dict)

    def arrive(self, parcel_id: UUID, location_id: UUID, at: datetime) -> Arrival:
        self.held[parcel_id] = location_id
        return Arrival(at + timedelta(days=3), capacity_reserved=True)

    def leave(self, parcel_id: UUID) -> None:
        self.held.pop(parcel_id, None)


class NotConnected:
    """Answers any question with the same refusal, so nothing is applied without its facts."""

    def __getattr__(self, name: str) -> NoReturn:
        raise Unavailable("Custody changes are not available here yet.")


def custody_stand_ins(
    fakes: FakeCustodyPartners, facts: ParcelFacts | None = None
) -> CustodyPartners:
    known = facts or ParcelFacts(
        payments=_always(SettledPayments()),
        places=_always(RoomyPlaces()),
        sites=_always(fakes.compartments),
        approvers=StaffApprovers,
    )
    return CustodyPartners(
        parcels=lambda uow: ParcelsForCustody(uow, known),
        grants=_always(fakes.grants),
        papers=_always(fakes.papers),
        compartments=_always(fakes.compartments),
    )


CUSTODY_NOT_CONNECTED = CustodyPartners(
    parcels=_always(NotConnected()),
    grants=_always(NotConnected()),
    papers=_always(NotConnected()),
    compartments=_always(NotConnected()),
)


@lru_cache
def custody_partners(*, in_development: bool) -> CustodyPartners:
    """Outside local and test environments a device's events are refused with 503 until the real
    grants, payments and compartments are connected. The device keeps them and sends them again."""
    return custody_stand_ins(FakeCustodyPartners()) if in_development else CUSTODY_NOT_CONNECTED


def configured_custody_partners() -> CustodyPartners:
    return custody_partners(in_development=DatabaseSettings().in_development)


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
