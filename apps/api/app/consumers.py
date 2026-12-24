from app.features.identity.consumers import notice_consumer, sign_in_code_consumer
from app.features.parcels.consumers import parcel_consumers
from app.partners import configured_parcel_partners
from app.shared.consumers import Consumers

CONSUMERS = Consumers(
    [
        sign_in_code_consumer(),
        notice_consumer(),
        *parcel_consumers(configured_parcel_partners),
    ]
)
