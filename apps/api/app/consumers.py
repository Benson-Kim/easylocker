from collections.abc import Sequence
from functools import lru_cache

from app.features.access_grants.consumers import GrantDelivery, access_grant_consumers
from app.features.access_grants.events import CODE_LOCKED
from app.features.buyers.consumers import buyer_consumers
from app.features.custody.consumers import custody_consumers
from app.features.devices.consumers import device_consumers
from app.features.identity.consumers import notice_consumer, sign_in_code_consumer
from app.features.identity.events import ROLE_ENDED
from app.features.identity.queries import staff_hold
from app.features.locations.consumers import location_consumers
from app.features.messages.consumers import message_consumers
from app.features.messages.events import NOT_TOLD
from app.features.messages.ports import SmsProvider
from app.features.messages.wiring import providers_from
from app.features.number_changes.consumers import number_change_consumers
from app.features.number_changes.events import (
    CHANGE_OBJECTED,
    CHANGE_WRITTEN,
    GIVEN_TO_EARLIER_NUMBER,
)
from app.features.parcels.consumers import parcel_consumers, recipient_consumers
from app.features.parcels.events import PARCEL_CHANGED
from app.features.pay_on_delivery.consumers import pay_on_delivery_consumers
from app.partners import (
    BUYER_PARTNERS,
    CUSTODY_PARTNERS,
    MESSAGE_PARTNERS,
    PARCEL_PARTNERS,
    grant_tools_from_settings,
)
from app.partners.messages import (
    PaymentMessages,
    QueuedCodes,
    QueuedNumberNotices,
    QueuedParcelNotices,
    QueuedSignInMessages,
    heard_late,
)
from app.partners.payments import AnswerersOfSellers
from app.shared.consumers import Consumers
from app.shared.settings import MessageSettings


@lru_cache
def providers() -> Sequence[SmsProvider]:
    """The worker does not start without one outside development."""
    return providers_from(MessageSettings())


CONSUMERS = Consumers(
    [
        *buyer_consumers(lambda: BUYER_PARTNERS),
        sign_in_code_consumer(QueuedSignInMessages),
        notice_consumer(QueuedSignInMessages),
        *device_consumers(),
        *location_consumers(),
        *parcel_consumers(PARCEL_PARTNERS, QueuedParcelNotices),
        *recipient_consumers(PARCEL_PARTNERS, QueuedParcelNotices),
        *custody_consumers(
            CUSTODY_PARTNERS,
            code_locked=CODE_LOCKED,
            not_told=NOT_TOLD,
            number_asked=CHANGE_WRITTEN,
            number_objected=CHANGE_OBJECTED,
            given_to_earlier_number=GIVEN_TO_EARLIER_NUMBER,
            role_ended=ROLE_ENDED,
            still_hold=staff_hold,
        ),
        *access_grant_consumers(lambda: GrantDelivery(grant_tools_from_settings(), QueuedCodes)),
        *pay_on_delivery_consumers(
            AnswerersOfSellers, lambda work: PaymentMessages(work, MESSAGE_PARTNERS, providers)
        ),
        *number_change_consumers(QueuedNumberNotices),
        *message_consumers(
            MESSAGE_PARTNERS, providers, parcel_changed=PARCEL_CHANGED, heard_late=heard_late
        ),
    ]
)
