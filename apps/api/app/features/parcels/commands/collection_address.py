from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.parcels.commands import refusals
from app.features.parcels.domain.collection_address import CollectionAddress
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import Addresses, CollectionAddresses
from app.shared.areas import known_area
from app.shared.errors import Forbidden, StaleVersion
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class SetCollectionAddress:
    """version is 0 when the seller has none yet."""

    address_id: UUID
    version: int


class CollectionAddressHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        places: CollectionAddresses,
        addresses: Addresses,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._places = places
        self._addresses = addresses
        self._audit = audit

    def permit(self) -> None:
        self._policy.manage_collection_address(self._context.actor)

    def set(self, command: SetCollectionAddress) -> CollectionAddress:
        scope = self._policy.manage_collection_address(self._context.actor)
        if scope.organisation_id is None:
            raise Forbidden
        address = self._addresses.get_owned(scope, command.address_id)
        if address is None:
            raise refusals.address_not_found()
        if address.area is None:
            raise refusals.address_without_area()
        known_area(address.area)
        now, current = self._context.now(), self._places.of(scope.organisation_id)
        if command.version != (current.version if current else 0):
            raise StaleVersion
        if current is None:
            place = CollectionAddress(str(uuid4()), str(scope.organisation_id), address.id)
            self._places.add(place, now)
        else:
            place = current.moved_to(address.id)
            self._places.save(place, current.version, now)
        self._audit.record(
            AuditRecord(
                "collection_address.set",
                Subject("collection_address", scope.organisation_id),
                {},
                version=place.version,
            )
        )
        return place
