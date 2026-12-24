from collections.abc import Sequence

from app.features.capacity.wiring import RELEASE_EXPIRED
from app.features.custody.wiring import custody_jobs
from app.partners import configured_custody_partners
from app.shared.jobs import Job

JOBS: Sequence[Job] = (RELEASE_EXPIRED, *custody_jobs(configured_custody_partners))
