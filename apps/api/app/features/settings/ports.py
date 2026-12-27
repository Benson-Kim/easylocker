from datetime import datetime
from typing import Protocol, TypeVar
from uuid import UUID

from app.features.settings.domain.change import SettingChange
from app.features.settings.domain.registry import SettingKey
from app.features.settings.domain.request import SettingRequest
from app.features.settings.domain.scopes import EVERYWHERE, Placement, SettingScope

T = TypeVar("T")


class SettingChanges(Protocol):
    def latest_revision(self, name: str, scope: SettingScope) -> int:
        """0 when the setting has never been changed in this scope."""

    def add(self, change: SettingChange) -> None:
        """Raises StaleVersion when another change took the same revision."""


class SettingRequests(Protocol):
    """Every read locks the row until the transaction ends."""

    def add(self, request: SettingRequest) -> None:
        """Raises Conflict when someone else just asked for the same setting."""

    def find_locked(self, request_id: UUID) -> SettingRequest | None: ...

    def open_for(self, name: str, scope: SettingScope) -> SettingRequest | None: ...

    def save(self, request: SettingRequest, expected_version: int) -> None: ...


class Standing(Protocol):
    def may_still_ask(self, person_id: UUID) -> bool:
        """Whether this person is still staff who may change settings."""


class SettingValues(Protocol):
    """What other features read their settings through."""

    def value(self, key: SettingKey[T], at: datetime, placement: Placement = EVERYWHERE) -> T: ...
