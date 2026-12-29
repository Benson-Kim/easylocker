from collections.abc import Collection, Sequence
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.features.cases.domain.case import Case, CaseRules, Entry
from app.features.cases.domain.picture import Picture


class Cases(Protocol):
    def add(self, case: Case) -> bool:
        """False when another one about this parcel is not closed yet."""

    def lock(self, case_id: UUID) -> Case | None: ...

    def lock_open(self, parcel_id: UUID) -> Case | None: ...

    def lock_newest(self, parcel_id: UUID) -> Case | None: ...

    def save(self, case: Case, before: int) -> None: ...

    def write(self, entry: Entry) -> None: ...

    def silent(self, now: datetime, limit: int) -> Sequence[UUID]: ...


class Photos(Protocol):
    """Private pictures. Only this feature reads them."""

    def keep(self, photo_id: UUID, parcel_id: UUID, visit_id: UUID, picture: Picture) -> None: ...

    def attach(self, photo_ids: Collection[UUID], visit_id: UUID, entry: Entry) -> int:
        """How many of them were there, sent by this visit and not used yet."""

    def forget(self, closed_before: datetime, unused_since: datetime, limit: int) -> int: ...


class RulesInForce(Protocol):
    def at(self, moment: datetime) -> CaseRules: ...


class Surroundings(Protocol):
    """What a case needs from the parcel, the people of support and the messages. Everything
    happens in the transaction of the case."""

    def corrected_at(self, parcel_id: UUID) -> datetime | None:
        """The recipient's number was changed then, so another person reads from there on."""

    def read_by(self, now: datetime, working_days: int) -> datetime: ...

    def opened(self, case: Case) -> None:
        """The recipient has it in writing, the seller hears of what is theirs to answer, and a
        person gets a task."""

    def waits_for_us(self, case: Case) -> None: ...

    def rests(self, case: Case) -> None:
        """The task is over until the buyer writes again."""

    def asked(self, case: Case, entry: Entry) -> None: ...

    def answered(self, case: Case, entry: Entry) -> None: ...
