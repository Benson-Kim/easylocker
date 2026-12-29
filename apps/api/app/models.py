from app.features.access_grants import tables as access_grants
from app.features.approvals import tables as approvals
from app.features.buyers import tables as buyers
from app.features.capacity import tables as capacity
from app.features.claims import tables as claims
from app.features.compliance import tables as compliance
from app.features.counter import tables as counter
from app.features.custody import tables as custody
from app.features.devices import tables as devices
from app.features.holds import tables as holds
from app.features.identity import tables as identity
from app.features.locations import tables as locations
from app.features.messages import tables as messages
from app.features.parcels import tables as parcels
from app.features.pay_on_delivery import tables as pay_on_delivery
from app.features.pricing import tables as pricing
from app.features.settings import tables as settings
from app.features.terms import tables as terms
from app.features.visits import tables as visits
from app.shared import audit, idempotency, outbox
from app.shared.database import Base

__all__ = [
    "access_grants",
    "approvals",
    "audit",
    "buyers",
    "capacity",
    "claims",
    "compliance",
    "counter",
    "custody",
    "devices",
    "holds",
    "idempotency",
    "identity",
    "locations",
    "messages",
    "metadata",
    "outbox",
    "parcels",
    "pay_on_delivery",
    "pricing",
    "settings",
    "terms",
    "visits",
]

metadata = Base.metadata
