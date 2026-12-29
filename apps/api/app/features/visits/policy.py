from dataclasses import dataclass
from uuid import UUID

from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


@dataclass(frozen=True)
class Reach:
    """Whose visits somebody may see. A seller sees those to its own buyers, and nothing about
    the rider or their pay."""

    everything: bool = False
    rider_id: UUID | None = None
    carrier_id: UUID | None = None
    seller_id: UUID | None = None


class VisitPolicy:
    def read(self, actor: Actor) -> Reach:
        if actor.scope_for(Permission.VISITS_READ).everything:
            return Reach(everything=True)
        held = actor.access.own
        organisation = actor.organisation_id
        return Reach(
            rider_id=actor.id,
            carrier_id=organisation if Permission.RIDERS_READ in held else None,
            seller_id=organisation if Permission.PARCELS_READ in held else None,
        )

    def read_terms(self, actor: Actor) -> None:
        actor.scope_for(Permission.VISITS_READ)

    def decide(self, actor: Actor) -> UUID:
        if not actor.scope_for(Permission.VISITS_DECIDE).everything or actor.id is None:
            raise Forbidden
        return actor.id
