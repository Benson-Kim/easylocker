from collections.abc import Mapping
from datetime import datetime
from typing import Any, get_args

from pydantic import BaseModel

from app.shared.sensitive import is_sensitive_name


class ReadView(BaseModel):
    """What a read answers with. as_of is the server time the data was read, filled in here.
    Date the page, not the items in it."""

    as_of: datetime


class _ReadAt:
    def __init__(self, result: Any, as_of: datetime) -> None:
        self._result = result
        self.as_of = as_of

    def __getattr__(self, name: str) -> Any:
        return getattr(self._result, name)


def render(result: Any, view: type[BaseModel], as_of: datetime) -> Any:
    if issubclass(view, ReadView):
        dated = isinstance(result, Mapping)
        result = {**result, "as_of": as_of} if dated else _ReadAt(result, as_of)
    return view.model_validate(result, from_attributes=True).model_dump(mode="json")


def sensitive_fields(view: Any) -> list[str]:
    """Names in the view, or in views inside it, that must not be stored."""
    found: list[str] = []
    waiting, seen = [view], set()
    while waiting:
        current = waiting.pop()
        waiting += get_args(current)
        if not isinstance(current, type) or not issubclass(current, BaseModel) or current in seen:
            continue
        seen.add(current)
        for name, field in current.model_fields.items():
            sent_as = field.serialization_alias or name
            if is_sensitive_name(name) or is_sensitive_name(sent_as):
                found.append(f"{current.__name__}.{name}")
            waiting.append(field.annotation)
    return sorted(found)
