from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.holds.domain.hold import Held, Hold, HoldScope, HoldStep


@dataclass(frozen=True)
class SubjectCard:
    """label is what staff call it. with_person is who carries the parcel now."""

    id: UUID
    label: str = field(repr=False)
    has_ended: bool = False
    is_with_us: bool = True
    with_person: UUID | None = None


class Subjects(Protocol):
    def is_own(self, scope: HoldScope, subject_id: UUID, person_id: UUID) -> bool:
        """Whether this person has a part in it: a parcel for them, or a seller they work for."""

    def hold(self, scope: HoldScope, subject_id: UUID) -> SubjectCard | None:
        """A parcel stays locked until the transaction ends, so that no hand-over comes between."""

    def end_with_authority(self, parcel_id: UUID, hold_id: UUID) -> None:
        """The parcel is out of our hands for good, and both sides may know."""


class Labels(Protocol):
    """For staff who read about holds. Takes no lock."""

    def of(self, subjects: Collection[tuple[HoldScope, UUID]]) -> Mapping[UUID, str]: ...

    def parcel(self, parcel_id: UUID) -> Held | None: ...


class Holds(Protocol):
    def add(self, hold: Hold) -> None:
        """Raises Conflict when the same thing is on hold already."""

    def open_about(self, scope: HoldScope, subject_id: UUID | None) -> Hold | None:
        """Locked. Whatever is not over yet."""

    def find_locked(self, hold_id: UUID) -> Hold | None: ...

    def save(self, hold: Hold, expected_version: int) -> None: ...

    def note(self, hold: Hold, step: HoldStep, by: UUID, text: str, now: datetime) -> None: ...


class HoldRules(Protocol):
    def agree_within(self, now: datetime) -> timedelta: ...

    def request_valid_for(self, now: datetime) -> timedelta: ...

    def review_every(self, now: datetime) -> timedelta: ...

    def fresh_for(self, now: datetime) -> timedelta: ...

    def still_manages(self, person_id: UUID) -> bool:
        """Whether whoever asked still works here and may still ask."""
