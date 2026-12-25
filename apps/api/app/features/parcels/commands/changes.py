from dataclasses import dataclass, field
from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.domain.facts import CancelReason
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.return_request import ReturnGrounds
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import (
    Locations,
    ParcelRepository,
    ReturnLegs,
    ReturnNotPricedError,
)
from app.shared.errors import StaleVersion
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


@dataclass(frozen=True)
class CancelParcel:
    parcel_id: UUID
    version: int
    reason: CancelReason
    note: str = field(default="", repr=False)


@dataclass(frozen=True)
class RequestReturn:
    parcel_id: UUID
    version: int


def _load(parcels: ParcelRepository, scope: Scope, parcel_id: UUID, version: int) -> Parcel:
    parcel = parcels.get_owned(scope, parcel_id)
    if parcel is None:
        raise refusals.parcel_not_found()
    if parcel.version != version:
        raise StaleVersion
    return parcel


class CancelParcelHandler:
    """The space it held is given back by a consumer of the announcement."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        journal: ParcelJournal,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._journal = journal

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.cancel(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: CancelParcel) -> Parcel:
        scope = self._policy.cancel(self._context.actor)
        parcel = _load(self._parcels, scope, command.parcel_id, command.version)
        with telling_the_person():
            parcel.cancel(command.reason, self._context.now(), command.note)
        self._parcels.save(parcel)
        self._journal.record("parcel.cancelled", parcel)
        return parcel


class RequestReturnHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        locations: Locations,
        return_legs: ReturnLegs,
        journal: ParcelJournal,
        *,
        attempt_limit: int,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._locations = locations
        self._return_legs = return_legs
        self._journal = journal
        self._attempt_limit = attempt_limit

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.request_return(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: RequestReturn) -> Parcel:
        scope = self._policy.request_return(self._context.actor)
        parcel = _load(self._parcels, scope, command.parcel_id, command.version)
        grounds = self._grounds(parcel.record)
        if grounds.already_planned:
            raise refusals.return_already_planned()
        reason = grounds.reason()
        if reason is None:
            raise refusals.return_not_possible()
        try:
            leg = self._return_legs.plan(parcel.record)
        except ReturnNotPricedError:
            raise refusals.return_not_priced() from None
        with telling_the_person():
            parcel.plan_return(leg, reason, self._attempt_limit, self._context.now())
        self._parcels.save(parcel)
        self._journal.record("parcel.return_requested", parcel)
        return parcel

    def _grounds(self, record: ParcelRecord) -> ReturnGrounds:
        location_id = record.destination.location_id
        card = self._locations.cards([location_id]).get(location_id) if location_id else None
        return ReturnGrounds(
            status=record.status,
            already_planned=record.route.open_return_leg is not None,
            refused_at_door=record.door_refusal is not None,
            failed_attempts=record.failed_attempts,
            attempt_limit=self._attempt_limit,
            destination_unavailable=card is not None and not card.accepts_parcels,
        )
