from collections.abc import Callable, Collection
from uuid import UUID

from sqlalchemy.orm import Session

from app.shared.access import Permission

StillHold = Callable[[Session, Collection[UUID], Permission], bool]
"""Whether every one of these people works for the platform now and has the permission. For a step
that two people agreed to earlier, because one of them may have left since."""


def nobody_known(session: Session, people: Collection[UUID], permission: Permission) -> bool:
    return False
