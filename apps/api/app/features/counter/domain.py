from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import UUID


class CounterPlace(str, Enum):
    HERE = "HERE"
    EXPECTED = "EXPECTED"


class Said(str, Enum):
    """What the people of a shop say about a parcel. NOT_FOUND is one they should have."""

    NOT_FOUND = "NOT_FOUND"
    NOT_ORDERED = "NOT_ORDERED"
    EMPTY = "EMPTY"
    DAMAGED = "DAMAGED"


@dataclass(frozen=True)
class Shelf:
    """Where a parcel was put down. stay_id names the hand-off that brought it in, so that a shelf
    from an earlier stay is never shown for a later one."""

    parcel_id: UUID
    location_id: UUID
    stay_id: UUID
    name: str
    put_by: UUID
    put_at: datetime


@dataclass(frozen=True)
class CounterReport:
    """Added and never changed. What becomes of it is written on the case."""

    id: UUID
    number: str
    exception_id: UUID
    parcel_id: UUID
    location_id: UUID
    what: Said
    words: str | None = field(repr=False)
    said_by: UUID
    created_at: datetime


def spoken(number: str) -> str:
    """In two halves, as it was given to the shop."""
    return f"{number[:4]} {number[4:]}"


def plain(number: str) -> str:
    """As people type it: with or without the space, in small letters."""
    return "".join(number.split()).upper()
