from collections.abc import Sequence

from app.features.capacity.wiring import RELEASE_EXPIRED
from app.shared.jobs import Job

JOBS: Sequence[Job] = (RELEASE_EXPIRED,)
