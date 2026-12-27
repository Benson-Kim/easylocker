from collections.abc import Collection
from uuid import UUID

from sqlalchemy.orm import Session

from app.shared.access import Permission


def everybody_stays(session: Session, people: Collection[UUID], permission: Permission) -> bool:
    """For people that only a stand-in for sign-in knows."""
    return True
