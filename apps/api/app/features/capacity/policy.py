from app.shared.access import Permission
from app.shared.request_context import Actor


class CapacityPolicy:
    """Reserving, occupying and releasing are steps of moving a parcel, which the parcel feature
    authorises. Looking inside a location and draining it are decided by the location's policy."""

    def choose_destination(self, actor: Actor) -> None:
        actor.scope_for(Permission.PARCELS_BOOK)
