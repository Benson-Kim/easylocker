from app.features.custody.consumers import custody_consumers
from app.features.identity.consumers import sign_in_code_consumer
from app.features.parcels.consumers import parcel_consumers
from app.partners import configured_custody_partners, configured_parcel_partners
from app.shared.consumers import Consumers

CONSUMERS = Consumers(
    [
        sign_in_code_consumer(),
        *parcel_consumers(configured_parcel_partners),
        *custody_consumers(configured_custody_partners),
    ]
)
