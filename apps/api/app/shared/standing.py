from collections.abc import Callable, Collection, Mapping
from uuid import UUID

from sqlalchemy.orm import Session

from app.shared.access import Permission
from app.shared.ports import Subject

StillHold = Callable[[Session, Collection[UUID], Permission], bool]
"""Whether every one of these people works for the platform now and has the permission. For a step
that two people agreed to earlier, because one of them may have left since."""

NamesOf = Callable[[Session, Collection[UUID]], Mapping[UUID, str]]
"""What our own people are called, to show one colleague who another one was."""


IsOwn = Callable[[Session, Subject, Collection[UUID]], bool]
"""Whether one of these people has a part in what the step is about: it is for them, or from a
seller they work for."""


def everybodys_own(session: Session, subject: Subject, people: Collection[UUID]) -> bool:
    return True


def nobody_named(session: Session, people: Collection[UUID]) -> Mapping[UUID, str]:
    return {}


def nobody_known(session: Session, people: Collection[UUID], permission: Permission) -> bool:
    return False
