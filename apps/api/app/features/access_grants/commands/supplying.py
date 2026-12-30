from collections.abc import Iterator, Mapping, Sequence
from uuid import UUID

from app.features.access_grants.commands.on_devices import (
    MOST_IN_A_BATCH,
    ArmGrant,
    DeviceBatches,
)
from app.features.access_grants.domain.grant import GrantPurpose, GrantScope
from app.features.access_grants.domain.needs import ParcelFacts
from app.features.access_grants.domain.supply import hand_off_with, is_given_on_by, scopes_for
from app.features.access_grants.ports import (
    AccessGrants,
    AnsweredPayments,
    DeviceRegister,
    ExpectedParcels,
    StoppedParcels,
)
from easylocker_rules import Holder

PARCELS_AT_ONCE = 200


def stopped_with(
    holder: Holder | None, parcels: ExpectedParcels, stopped: StoppedParcels
) -> Mapping[UUID, str]:
    """The numbers of the parcels this holder has in the hand or on the shelf and may not let go."""
    found: set[UUID] = set()
    after: UUID | None = None
    while holder and (page := parcels.page(holder, after, PARCELS_AT_ONCE)):
        found.update(stopped.among([item.id for item in page if item.held_by == holder]))
        after = page[-1].id
    return parcels.tracking_numbers(found)


class Supplying:
    """Gives a device the codes it will have to check, before it needs them, and takes back those
    it has no use for any more. It compares what the device holds with what it should hold, so a
    poll that comes late, twice or after a lost answer ends the same."""

    def __init__(
        self,
        register: DeviceRegister,
        parcels: ExpectedParcels,
        payments: AnsweredPayments,
        grants: AccessGrants,
        batches: DeviceBatches,
    ) -> None:
        self._register = register
        self._parcels = parcels
        self._payments = payments
        self._grants = grants
        self._batches = batches

    def next_batch(self, device_id: UUID) -> bool:
        """Makes one message when there is something to say. The device's row is held from here,
        so two polls at once do not say it twice."""
        if self._register.lock_active(device_id) is None:
            return False
        holder = self._register.standing_of(device_id).speaks_for
        wanted = {arm.grant_id: arm for arm in self._wanted(holder)} if holder else {}
        held = frozenset(self._grants.held_by(device_id))
        useless = sorted(held - wanted.keys())[:MOST_IN_A_BATCH]
        missing = [arm for grant_id, arm in wanted.items() if grant_id not in held]
        arms = missing[: MOST_IN_A_BATCH - len(useless)]
        return self._batches.make(device_id, arms, useless).batch is not None

    def _wanted(self, holder: Holder) -> Iterator[ArmGrant]:
        after: UUID | None = None
        while page := self._parcels.page(holder, after, PARCELS_AT_ONCE):
            yield from self._for(page, holder)
            after = page[-1].id

    def _for(self, parcels: Sequence[ParcelFacts], holder: Holder) -> Iterator[ArmGrant]:
        """The recipient's code stays here until a payment on delivery was answered. A device
        without it cannot let the parcel go, also when it is offline."""
        answered = self._payments.among([item.id for item in parcels if item.pays_on_delivery])
        ready: dict[GrantScope, UUID] = {
            grant.scope: grant.id
            for grant in self._grants.open_for([parcel.id for parcel in parcels])
        }
        by_id = {parcel.id: parcel for parcel in parcels}
        for scope, grant_id in ready.items():
            held = by_id[scope.parcel_id]
            if is_given_on_by(scope, held, holder):
                yield ArmGrant(grant_id, hand_off_with(grant_id, scope, held, holder))
        for parcel in parcels:
            waits = parcel.pays_on_delivery and parcel.id not in answered
            for scope in scopes_for(parcel, holder):
                if scope not in ready or (waits and scope.purpose is GrantPurpose.HANDOVER):
                    continue
                grant_id = ready[scope]
                yield ArmGrant(grant_id, hand_off_with(grant_id, scope, parcel, holder))
