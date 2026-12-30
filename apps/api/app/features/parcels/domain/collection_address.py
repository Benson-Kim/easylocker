from dataclasses import dataclass, replace

from app.features.parcels.domain.values import require_text


@dataclass(frozen=True)
class CollectionAddress:
    """Where a seller's parcels are picked up. The address itself is never edited: moving means
    another address."""

    id: str
    organisation_id: str
    address_id: str
    version: int = 1

    def __post_init__(self) -> None:
        require_text(self.organisation_id, "the seller")
        require_text(self.address_id, "an address id")

    def moved_to(self, address_id: str) -> "CollectionAddress":
        return replace(self, address_id=address_id, version=self.version + 1)
