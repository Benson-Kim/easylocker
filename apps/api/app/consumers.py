from app.features.custody.consumers import custody_consumers
from app.features.identity.consumers import sign_in_code_consumer
from app.features.parcels.consumers import parcel_consumers
from app.partners import CUSTODY_PARTNERS, PARCEL_PARTNERS
from app.shared.consumers import Consumers

CONSUMERS = Consumers(
    [
        sign_in_code_consumer(),
        *parcel_consumers(PARCEL_PARTNERS),
        *custody_consumers(CUSTODY_PARTNERS),
    ]
)
