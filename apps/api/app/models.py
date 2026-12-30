from app.features.access_grants import tables as access_grants
from app.features.approvals import tables as approvals
from app.features.buyers import tables as buyers
from app.features.capacity import tables as capacity
from app.features.custody import tables as custody
from app.features.devices import tables as devices
from app.features.identity import tables as identity
from app.features.locations import tables as locations
from app.features.messages import tables as messages
from app.features.number_changes import tables as number_changes
from app.features.parcels import tables as parcels
from app.features.pay_on_delivery import tables as pay_on_delivery
from app.features.pricing import tables as pricing
from app.features.settings import tables as settings
from app.shared import audit, idempotency, outbox
from app.shared.database import Base

__all__ = [
    "access_grants",
    "approvals",
    "audit",
    "buyers",
    "capacity",
    "custody",
    "devices",
    "idempotency",
    "identity",
    "locations",
    "messages",
    "metadata",
    "number_changes",
    "outbox",
    "parcels",
    "pay_on_delivery",
    "pricing",
    "settings",
]

metadata = Base.metadata
