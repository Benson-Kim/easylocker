from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from app.features.parcels.domain.errors import InvalidParcelDataError
from app.features.parcels.domain.values import RecipientSnapshot

EDITABLE = frozenset({"name", "phone", "email", "address_id"})


@dataclass(frozen=True)
class SavedRecipient:
    """One entry of a seller's own address book. Booked parcels keep their own copy."""

    id: str
    organisation_id: str
    contact: RecipientSnapshot
    address_id: str | None
    version: int = 1

    def edited(self, changes: Mapping[str, Any]) -> "SavedRecipient":
        """`changes` holds only what was sent, so a field left out keeps its value."""
        unknown = changes.keys() - EDITABLE
        if unknown or not changes:
            raise InvalidParcelDataError("nothing to change, or a field that cannot be changed")
        contact = {name: value for name, value in changes.items() if name != "address_id"}
        return replace(
            self,
            contact=replace(self.contact, **contact),
            address_id=changes.get("address_id", self.address_id),
            version=self.version + 1,
        )
