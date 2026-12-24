from app.features.identity.consumers import sign_in_code_consumer
from app.features.parcels.consumers import parcel_consumers
from app.partners import PARCEL_PARTNERS
from app.shared.consumers import Consumers

CONSUMERS = Consumers([sign_in_code_consumer(), *parcel_consumers(PARCEL_PARTNERS)])
