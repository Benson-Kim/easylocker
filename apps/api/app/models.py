from app.features.capacity import tables as capacity
from app.features.locations import tables as locations
from app.features.pricing import tables as pricing
from app.features.settings import tables as settings
from app.shared import audit, idempotency, outbox
from app.shared.database import Base

__all__ = [
    "audit",
    "capacity",
    "idempotency",
    "locations",
    "metadata",
    "outbox",
    "pricing",
    "settings",
]

metadata = Base.metadata
