from collections.abc import Collection
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.shared.access import Permission

ALWAYS_FRESH = datetime.max.replace(tzinfo=timezone.utc)
"""When people signed in that only a stand-in for sign-in knows."""


def everybody_stays(session: Session, people: Collection[UUID], permission: Permission) -> bool:
    """For the same people."""
    return True
