from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.parcels.commands import refusals
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.loading import load_at_version
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.domain.legs import Carrier
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import ParcelRepository, Riders
from app.shared.errors import Unauthenticated
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class GiveToRider:
    parcel_id: UUID
    version: int
    rider_id: UUID


class DispatchHandler:
    """Says who carries the parcel next, so that their phone can have the code before they are
    there. Who really carries it is what custody says."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        riders: Riders,
        journal: ParcelJournal,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._riders = riders
        self._journal = journal

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.dispatch(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: GiveToRider) -> Parcel:
        scope = self._policy.dispatch(self._context.actor)
        parcel = load_at_version(self._parcels, scope, command.parcel_id, command.version)
        leg = parcel.record.route.next_to_start
        if leg is None:
            raise refusals.no_leg_to_give()
        employers = self._riders.employers_of(command.rider_id)
        if not employers:
            raise refusals.rider_not_found()
        licensees = self._riders.licensees(employers)
        licensed = [employer for employer in employers if employer in licensees]
        if not licensed:
            raise refusals.carrier_not_licensed()
        payee = leg.payee_organisation_id
        chosen = payee if payee in licensed else licensed[0]
        carrier = Carrier(chosen, str(command.rider_id))
        if leg.carrier == carrier:
            return parcel
        lacking = self._riders.papers_lacking(command.rider_id)
        if lacking:
            raise refusals.rider_papers_missing(lacking)
        now, person = self._context.now(), self._context.actor.id
        if person is None:
            raise Unauthenticated
        with telling_the_person():
            if leg.status == "PLANNED":
                parcel.assign_leg(leg.id, carrier, now, licensees[chosen])
            else:
                parcel.reassign_leg(
                    leg.id, carrier, str(uuid4()), str(person), now, licensees[chosen]
                )
        self._parcels.save(parcel)
        self._journal.record("parcel.given_to_rider", parcel)
        return parcel
