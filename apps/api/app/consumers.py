from app.features.access_grants.consumers import access_grant_consumers
from app.features.access_grants.events import CODE_LOCKED
from app.features.claims.consumers import claim_consumers
from app.features.custody.consumers import custody_consumers
from app.features.devices.consumers import device_consumers
from app.features.holds.consumers import hold_consumers
from app.features.identity.consumers import notice_consumer, sign_in_code_consumer
from app.features.identity.events import ROLE_ENDED
from app.features.identity.queries import staff_hold
from app.features.locations.consumers import location_consumers
from app.features.parcels.consumers import parcel_consumers, recipient_consumers
from app.features.pay_on_delivery.consumers import pay_on_delivery_consumers
from app.features.terms.consumers import terms_consumers
from app.partners import CUSTODY_PARTNERS, PARCEL_PARTNERS
from app.partners.payments import AnswerersOfSellers
from app.shared.consumers import Consumers

CONSUMERS = Consumers(
    [
        sign_in_code_consumer(),
        notice_consumer(),
        *device_consumers(),
        *location_consumers(),
        *hold_consumers(),
        *terms_consumers(),
        *claim_consumers(),
        *parcel_consumers(PARCEL_PARTNERS),
        *recipient_consumers(PARCEL_PARTNERS),
        *custody_consumers(
            CUSTODY_PARTNERS,
            code_locked=CODE_LOCKED,
            role_ended=ROLE_ENDED,
            still_hold=staff_hold,
        ),
        *access_grant_consumers(),
        *pay_on_delivery_consumers(AnswerersOfSellers),
    ]
)
