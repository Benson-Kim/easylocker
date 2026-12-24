from datetime import datetime
from typing import Any, TypeVar

from app.features.settings.domain.registry import SettingKey
from app.features.settings.domain.scopes import EVERYWHERE, Placement, SettingScope

T = TypeVar("T")


class InMemorySettings:
    """Values hold from the start of time. Unset settings have their default."""

    def __init__(self) -> None:
        self._values: dict[tuple[str, SettingScope], Any] = {}

    def set(self, key: SettingKey[Any], value: Any, placement: Placement = EVERYWHERE) -> None:
        key.parse(value)
        self._values[key.name, placement.narrowest_first()[0]] = value

    def value(self, key: SettingKey[T], at: datetime, placement: Placement = EVERYWHERE) -> T:
        for scope in placement.narrowest_first():
            if (key.name, scope) in self._values:
                return key.parse(self._values[key.name, scope])
        return key.parse(key.default)
