from collections.abc import Sequence

from app.features.access_grants.wiring import EXPIRE_OVERDUE
from app.features.buyers.wiring import FORGET_VISITS
from app.features.capacity.wiring import RELEASE_EXPIRED
from app.features.claims.wiring import claim_jobs
from app.features.custody.wiring import custody_jobs
from app.features.holds.wiring import CHASE_HOLDS
from app.features.locations.wiring import START_NEW_TERMS
from app.features.messages.wiring import message_jobs
from app.features.parcels.wiring import parcel_jobs
from app.features.pay_on_delivery.wiring import CHASE_ANSWERS, RECORD_MISSING
from app.partners import CUSTODY_PARTNERS, MESSAGE_PARTNERS, PARCEL_PARTNERS
from app.partners.claiming_for import CLAIM_PARTNERS
from app.shared.jobs import Job

JOBS: Sequence[Job] = (
    RELEASE_EXPIRED,
    START_NEW_TERMS,
    EXPIRE_OVERDUE,
    CHASE_HOLDS,
    *claim_jobs(CLAIM_PARTNERS),
    CHASE_ANSWERS,
    RECORD_MISSING,
    FORGET_VISITS,
    *parcel_jobs(PARCEL_PARTNERS),
    *custody_jobs(CUSTODY_PARTNERS),
    *message_jobs(MESSAGE_PARTNERS),
)
