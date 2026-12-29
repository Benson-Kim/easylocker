from datetime import datetime
from typing import Protocol

from app.features.phone_menu.domain.session import MenuSession


class MenuSessions(Protocol):
    def open(self, session: MenuSession) -> MenuSession:
        """Locks the session with this reference, which is the given one when there was none. The
        same first step can come twice at the same moment."""

    def save(self, session: MenuSession) -> None: ...

    def forget(self, before: datetime, at_most: int) -> int: ...
