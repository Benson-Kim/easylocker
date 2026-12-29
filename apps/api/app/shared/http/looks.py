"""Counts whose name or number one person is shown, for the routes that show a recipient's."""

from collections.abc import Callable, Collection
from dataclasses import replace
from typing import Annotated, Any, Protocol
from uuid import UUID

from fastapi import Depends, Request

from app.shared.http.dependencies import CurrentContext
from app.shared.pagination import PageRequest
from app.shared.request_context import Actor, RequestContext

MOST_NAMES_ON_A_PAGE = 25


class LookCounter(Protocol):
    """Each refuses with TooManyRequests, and then nothing may be shown."""

    def is_counted(self, actor: Actor) -> bool: ...

    def open_parcel(self, context: RequestContext, parcel_id: UUID) -> None: ...

    def show_number(self, context: RequestContext, parcel_id: UUID) -> None: ...

    def show_names(
        self,
        context: RequestContext,
        parcel_ids: Collection[UUID],
        search: str | None,
        afterwards: Callable[[Callable[[], None]], None],
    ) -> None: ...


def _counter(request: Request) -> LookCounter:
    counter: LookCounter = request.app.state.look_counter()
    return counter


def look_at_parcel(request: Request, context: CurrentContext, parcel_id: UUID) -> None:
    _counter(request).open_parcel(context, parcel_id)


def look_at_number(request: Request, context: CurrentContext, parcel_id: UUID) -> None:
    _counter(request).show_number(context, parcel_id)


class NamesOnList:
    """The route reads inside this, and calls count with what it is about to send."""

    def __init__(self, counter: LookCounter, context: RequestContext) -> None:
        self._counter = counter
        self._context = context
        self._afterwards: list[Callable[[], None]] = []

    def __enter__(self) -> "NamesOnList":
        return self

    def __exit__(self, *_: object) -> None:
        for tell in self._afterwards:
            tell()

    def page(self, asked: PageRequest) -> PageRequest:
        """Somebody who is counted gets short pages, so that one page is not many looks."""
        if not self._counter.is_counted(self._context.actor):
            return asked
        return replace(asked, limit=min(asked.limit, MOST_NAMES_ON_A_PAGE))

    def count(self, parcel_ids: Collection[UUID], search: str | None = None) -> None:
        self._counter.show_names(self._context, parcel_ids, search, self._afterwards.append)


def names_on_list(request: Request, context: CurrentContext) -> NamesOnList:
    return NamesOnList(_counter(request), context)


COUNTED_PARCEL: Any = Depends(look_at_parcel)
COUNTED_NUMBER: Any = Depends(look_at_number)
CountedNames = Annotated[NamesOnList, Depends(names_on_list)]
