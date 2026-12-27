from collections.abc import Collection, Mapping
from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from app.features.compliance.domain.kinds import LicenceClass, PaperKind, SubjectKind, VehicleKind
from app.features.compliance.domain.paper import Paper, Subject


class Papers(Protocol):
    def add(self, paper: Paper) -> None: ...

    def find_locked(self, paper_id: UUID) -> Paper | None: ...

    def number_is_free(self, kind: PaperKind, number_key: str, subject_id: UUID) -> bool:
        """Whether no other subject has a checked paper with this number. Two people who check the
        same number at the same moment go one after the other."""

    def save(self, paper: Paper, expected_version: int) -> None: ...


class Subjects(Protocol):
    """What a paper can be about lives in other features."""

    def find(self, kind: SubjectKind, subject_id: UUID) -> Subject | None:
        """None for one that is not there, or that is no carrier, place or rider."""


class Keepers(Protocol):
    def keeps_papers(self, person_id: UUID) -> bool:
        """Whether this person is staff who may keep papers now."""


class PaperSettings(Protocol):
    def must_last(self, now: datetime) -> int: ...

    def classes(self, now: datetime) -> Mapping[VehicleKind, Collection[LicenceClass]]: ...


class Calendar(Protocol):
    def today(self) -> date: ...
