"""Counts what one person looks at, for the routes that show a recipient's name or number."""

from collections.abc import Callable
from typing import Any
from uuid import UUID

from fastapi import Depends, Request

from app.shared.http.dependencies import CurrentContext
from app.shared.request_context import RequestContext

CountLook = Callable[[RequestContext, UUID | None], None]
"""Refuses with TooManyRequests. The id is that of the parcel, when it is about one."""


def _counter(request: Request) -> CountLook:
    count: CountLook = request.app.state.count_look
    return count


def look_at_list(request: Request, context: CurrentContext) -> None:
    _counter(request)(context, None)


def look_at_parcel(request: Request, context: CurrentContext, parcel_id: UUID) -> None:
    _counter(request)(context, parcel_id)


COUNTED_LIST: Any = Depends(look_at_list)
COUNTED_PARCEL: Any = Depends(look_at_parcel)
