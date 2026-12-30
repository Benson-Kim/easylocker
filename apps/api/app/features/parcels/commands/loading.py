from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.ports import ParcelRepository
from app.shared.errors import StaleVersion
from app.shared.scope import Scope


def load_at_version(
    parcels: ParcelRepository, scope: Scope, parcel_id: UUID, version: int
) -> Parcel:
    """Under its lock, and only as the person saw it."""
    parcel = parcels.get_owned(scope, parcel_id)
    if parcel is None:
        raise refusals.parcel_not_found()
    if parcel.version != version:
        raise StaleVersion
    return parcel
