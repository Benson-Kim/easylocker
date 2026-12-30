from datetime import datetime
from typing import Protocol, TypeVar

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.registry import SettingKey
from app.features.settings.domain.scopes import EVERYWHERE, Placement, SettingScope

T = TypeVar("T")


class SettingChanges(Protocol):
    def latest_revision(self, name: str, scope: SettingScope) -> int:
        """0 when the setting has never been changed in this scope."""

    def add(self, change: SettingChange) -> None:
        """Raises StaleVersion when another change took the same revision."""


class SettingValues(Protocol):
    """What other features read their settings through."""

    def value(self, key: SettingKey[T], at: datetime, placement: Placement = EVERYWHERE) -> T: ...
