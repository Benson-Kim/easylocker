"""Which codes one device has to be able to check, before it needs them."""

from collections.abc import Iterator
from uuid import UUID, uuid5

from app.features.access_grants.domain.batch import HandOff
from app.features.access_grants.domain.grant import GrantPurpose, GrantScope
from app.features.access_grants.domain.needs import ParcelFacts, needs_of
from easylocker_rules import Holder


def scopes_for(parcel: ParcelFacts, holder: Holder) -> Iterator[GrantScope]:
    """What the parcel needs now and this rider or place would check."""
    for need in needs_of(parcel):
        if _checks(need.scope.purpose, parcel, holder):
            yield need.scope


def is_given_on_by(scope: GrantScope, parcel: ParcelFacts, holder: Holder) -> bool:
    """The rider who has it types the code that their colleague says."""
    return scope.purpose is GrantPurpose.TRANSFER and parcel.held_by == holder


def hand_off_with(
    grant_id: UUID, scope: GrantScope, parcel: ParcelFacts, holder: Holder
) -> HandOff:
    """Every device of one holder is given the same hand-over id, so that two of them that report
    one collection are seen to report the same one."""
    seller = Holder("SELLER", str(parcel.seller_id))
    ends = {
        GrantPurpose.COLLECT: (seller, holder),
        GrantPurpose.HANDOVER: (holder, Holder("RECIPIENT", str(parcel.id))),
        GrantPurpose.RETURN: (holder, seller),
        GrantPurpose.TRANSFER: (holder, Holder("RIDER", str(scope.bound_rider_id))),
    }[scope.purpose]
    return HandOff(uuid5(grant_id, holder.id), *ends)


def _checks(purpose: GrantPurpose, parcel: ParcelFacts, holder: Holder) -> bool:
    """A point hears of a parcel while it is still on its way there, a rider once the leg is
    theirs. A shop needs no code to take a parcel from its seller."""
    holds, rides = parcel.held_by == holder, holder.kind == "RIDER"
    next_leg = parcel.open_legs[0] if parcel.open_legs else None
    is_theirs = rides and next_leg is not None and str(next_leg.rider_id) == holder.id
    if purpose is GrantPurpose.COLLECT:
        return is_theirs
    if purpose is GrantPurpose.RETURN:
        return holds or is_theirs
    if purpose is GrantPurpose.HANDOVER:
        if rides:
            return parcel.goes_to_door and (holds or is_theirs)
        return str(parcel.point_id) == holder.id
    return False
