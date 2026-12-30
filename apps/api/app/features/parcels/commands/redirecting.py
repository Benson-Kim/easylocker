from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.parcels.commands import refusals
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.loading import load_at_version
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.domain.facts import RecipientConsent, RedirectOffer
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import LegPlan
from app.features.parcels.domain.values import Destination
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import Arrivals, Locations, ParcelRepository
from app.shared.ports import Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved


@dataclass(frozen=True)
class CollectHere:
    """Whoever sends it has just asked the recipient, on the number we have, and they agreed."""

    parcel_id: UUID
    version: int


class CollectHereHandler:
    """A parcel for a door was left at a shop near it. With the recipient's yes the shop becomes
    where they collect it. They get a new code on their own phone, so nobody else can."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        locations: Locations,
        arrivals: Arrivals,
        journal: ParcelJournal,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._locations = locations
        self._arrivals = arrivals
        self._journal = journal
        self._uninvolved = uninvolved

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.redirect(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: CollectHere) -> Parcel:
        scope, now = self._policy.redirect(self._context.actor), self._context.now()
        parcel = load_at_version(self._parcels, scope, command.parcel_id, command.version)
        self._uninvolved.require(Subject("parcel", command.parcel_id), self._context.actor.id)
        record = parcel.record
        held_by = record.holder
        card = self._locations.cards([held_by.id]).get(held_by.id)
        if held_by.kind != "LOCATION" or card is None or card.serves_as != "POINT":
            raise refusals.not_at_a_point()
        if not card.accepts_parcels:
            raise refusals.location_unavailable(card)
        here = Destination("POINT", location_id=held_by.id)
        no_trip = Money.zero(record.price.total.currency)
        leg = LegPlan(str(uuid4()), "FINAL", here.place, here.place, no_trip)
        offer = RedirectOffer(here, leg, record.size, has_capacity=True)
        consent = RecipientConsent(str(uuid4()), now)
        arrival = self._arrivals.arrive(command.parcel_id, UUID(held_by.id), now)
        with telling_the_person():
            parcel.redirect(offer, consent, now, arrival)
        self._parcels.save(parcel)
        self._journal.record(
            "parcel.collected_here", parcel, facts={"consent_record_id": consent.record_id}
        )
        return parcel
