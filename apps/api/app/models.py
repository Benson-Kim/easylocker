from app.features.access_grants import tables as access_grants
from app.features.capacity import tables as capacity
from app.features.identity import tables as identity
from app.features.locations import tables as locations
from app.features.parcels import tables as parcels
from app.features.pricing import tables as pricing
from app.features.settings import tables as settings
from app.shared import audit, idempotency, outbox
from app.shared.database import Base

__all__ = [
    "access_grants",
    "audit",
    "capacity",
    "idempotency",
    "identity",
    "locations",
    "metadata",
    "outbox",
    "parcels",
    "pricing",
    "settings",
]

metadata = Base.metadata
