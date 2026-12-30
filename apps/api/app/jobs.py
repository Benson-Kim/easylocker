from collections.abc import Sequence

from app.features.access_grants.wiring import EXPIRE_OVERDUE
from app.features.capacity.wiring import RELEASE_EXPIRED
from app.features.custody.wiring import custody_jobs
from app.features.locations.wiring import START_NEW_TERMS
from app.features.parcels.wiring import parcel_jobs
from app.features.pay_on_delivery.wiring import CHASE_ANSWERS, RECORD_MISSING
from app.features.payments.wiring import (
    PLACE_RECEIVED,
    WATCH_PAYMENTS,
    match_days,
    start_sweep,
)
from app.partners import CUSTODY_PARTNERS, PARCEL_PARTNERS, payment_provider_from_settings
from app.shared.jobs import Job

JOBS: Sequence[Job] = (
    RELEASE_EXPIRED,
    START_NEW_TERMS,
    EXPIRE_OVERDUE,
    CHASE_ANSWERS,
    RECORD_MISSING,
    WATCH_PAYMENTS,
    start_sweep(payment_provider_from_settings),
    PLACE_RECEIVED,
    match_days(payment_provider_from_settings),
    *parcel_jobs(PARCEL_PARTNERS),
    *custody_jobs(CUSTODY_PARTNERS),
)
