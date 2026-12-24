from collections.abc import Sequence

from app.features.access_grants.wiring import EXPIRE_OVERDUE
from app.features.capacity.wiring import RELEASE_EXPIRED
from app.features.custody.wiring import custody_jobs
from app.partners import CUSTODY_PARTNERS
from app.shared.jobs import Job

JOBS: Sequence[Job] = (RELEASE_EXPIRED, EXPIRE_OVERDUE, *custody_jobs(CUSTODY_PARTNERS))
