from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.compliance.domain.kinds import (
    RULES,
    CheckedHow,
    LicenceClass,
    PaperKind,
    SubjectKind,
    VehicleKind,
)
from app.features.compliance.domain.names import is_same_business, is_same_person, number_key
from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed

LOOKS_LIKE_A_LINK = ("://", "www.", "@")


class PaperStatus(str, Enum):
    WAITING = "waiting"
    CHECKED = "checked"
    REFUSED = "refused"
    WITHDRAWN = "withdrawn"


@dataclass(frozen=True)
class Vehicle:
    kind: VehicleKind
    registration: str = field(repr=False)


@dataclass(frozen=True)
class PaperFacts:
    """What is written on the paper. file_reference says where the copy is kept, never a link:
    a link to an identity paper would open for whoever has it."""

    kind: PaperKind
    number: str = field(repr=False)
    issuer: str
    holder_name: str = field(repr=False)
    valid_from: date
    valid_to: date
    file_reference: str = field(repr=False)
    licence_classes: tuple[LicenceClass, ...] = ()
    vehicle: Vehicle | None = None
    covers_delivery: bool | None = None

    def __post_init__(self) -> None:
        if self.valid_to < self.valid_from:
            raise ValidationFailed("It ends before it begins.", code="ends_before_it_begins")
        if not number_key(self.number):
            raise ValidationFailed("The number has no letter or digit.", code="invalid_number")
        if any(sign in self.file_reference.lower() for sign in LOOKS_LIKE_A_LINK):
            raise ValidationFailed(
                "Say where the copy is kept, without a link or an address.", code="no_links"
            )
        riding = self.kind is PaperKind.RIDING_LICENCE
        if riding != bool(self.licence_classes):
            raise ValidationFailed(
                "A riding licence, and only that, has classes.", code="licence_classes_needed"
            )
        insured = self.kind is PaperKind.MOTOR_INSURANCE
        if insured != (self.vehicle is not None) or insured != (self.covers_delivery is not None):
            raise ValidationFailed(
                "An insurance of a vehicle, and only that, names the vehicle and says whether it"
                " covers deliveries.",
                code="vehicle_needed",
            )


@dataclass(frozen=True)
class Subject:
    """Whom or what a paper is about, as our own records name it."""

    kind: SubjectKind
    id: UUID
    name: str = field(repr=False)


@dataclass
class Paper:
    """A paper counts only once a second person has checked it, and only on the days it names. What
    is written on it never changes: a new paper is a new record."""

    id: UUID
    subject_kind: SubjectKind
    subject_id: UUID
    facts: PaperFacts
    status: PaperStatus
    owner_id: UUID
    added_by: UUID
    checked_by: UUID | None
    checked_at: datetime | None
    checked_how: CheckedHow | None
    last_confirmed_at: datetime | None
    ended_by: UUID | None
    ended_at: datetime | None
    end_reason: str | None = field(repr=False)
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def add(cls, subject: Subject, facts: PaperFacts, by: UUID, now: datetime) -> "Paper":
        rule = RULES[facts.kind]
        if rule.subject is not subject.kind:
            raise ValidationFailed(
                f"This paper belongs to a {rule.subject.value}.", code="paper_of_another_kind"
            )
        if subject.id == by:
            raise Forbidden("Somebody else has to write down your papers.", code="about_yourself")
        _require_name(subject, facts)
        return cls(
            id=uuid4(),
            subject_kind=subject.kind,
            subject_id=subject.id,
            facts=facts,
            status=PaperStatus.WAITING,
            owner_id=by,
            added_by=by,
            checked_by=None,
            checked_at=None,
            checked_how=None,
            last_confirmed_at=None,
            ended_by=None,
            ended_at=None,
            end_reason=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def number_key(self) -> str:
        return number_key(self.facts.number)

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def check(
        self,
        subject: Subject,
        how: CheckedHow,
        by: UUID,
        today: date,
        now: datetime,
        *,
        number_is_free: bool,
    ) -> None:
        """The subject is looked at again, because it can have got another name since."""
        self._require(PaperStatus.WAITING)
        if by == self.added_by:
            raise Forbidden(
                "Somebody else has to check a paper that you added.", code="second_person_needed"
            )
        if by == self.subject_id:
            raise Forbidden("Somebody else has to check your papers.", code="about_yourself")
        if self.facts.valid_to < today:
            raise Conflict("This paper is over.", code="paper_over")
        _require_name(subject, self.facts)
        rule = RULES[self.facts.kind]
        if rule.at_source and how is CheckedHow.ORIGINAL_SEEN:
            raise Conflict(
                "Look this one up with whoever issued it: a copy or an original can be out of"
                " force.",
                code="ask_the_issuer",
            )
        if rule.one_holder and not number_is_free:
            raise Conflict(
                "This number is on a checked paper of somebody else. Ask the issuer whose it is.",
                code="number_used_elsewhere",
            )
        self.status = PaperStatus.CHECKED
        self.checked_by, self.checked_at, self.checked_how = by, now, how
        self.last_confirmed_at = now
        self._touch(now)

    def confirm(self, how: CheckedHow, now: datetime) -> None:
        """Still in force, by whoever issued it."""
        self._require(PaperStatus.CHECKED)
        if RULES[self.facts.kind].at_source and how is CheckedHow.ORIGINAL_SEEN:
            raise Conflict("Look this one up with whoever issued it.", code="ask_the_issuer")
        self.last_confirmed_at = now
        self._touch(now)

    def refuse(self, reason: str, by: UUID, now: datetime) -> None:
        """Whoever added it may take it back this way."""
        self._require(PaperStatus.WAITING)
        self._end(PaperStatus.REFUSED, reason, by, now)

    def withdraw(self, reason: str, by: UUID, now: datetime) -> None:
        """At once, and by one person: a paper that is not in force must stop counting today."""
        self._require(PaperStatus.CHECKED)
        self._end(PaperStatus.WITHDRAWN, reason, by, now)

    def give_to(self, owner_id: UUID, now: datetime) -> None:
        self.owner_id = owner_id
        self._touch(now)

    def snapshot(self) -> dict[str, Any]:
        """Neither the number nor a name: for a rider both are personal."""
        return {
            "subject_kind": self.subject_kind.value,
            "subject_id": str(self.subject_id),
            "kind": self.facts.kind.value,
            "status": self.status.value,
            "valid_from": self.facts.valid_from.isoformat(),
            "valid_to": self.facts.valid_to.isoformat(),
            "checked_how": self.checked_how.value if self.checked_how else None,
            "owner_id": str(self.owner_id),
        }

    def _require(self, needed: PaperStatus) -> None:
        if self.status is not needed:
            raise Conflict(f"This paper is {self.status.value}.", code="paper_status")

    def _end(self, status: PaperStatus, reason: str, by: UUID, now: datetime) -> None:
        self.status, self.end_reason = status, reason
        self.ended_by, self.ended_at = by, now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


def _require_name(subject: Subject, facts: PaperFacts) -> None:
    if not RULES[facts.kind].named:
        return
    fits = is_same_person if subject.kind is SubjectKind.RIDER else is_same_business
    if not fits(subject.name, facts.holder_name):
        raise Conflict(
            "This paper is in another name than the one we have on record.", code="other_name"
        )


@dataclass(frozen=True)
class RidingPapers:
    """The papers of one rider that count today."""

    classes: frozenset[LicenceClass]
    has_licence: bool
    insured: tuple[Vehicle, ...]
    without_motor: bool

    def missing(self, allowed: dict[VehicleKind, Collection[LicenceClass]]) -> tuple[str, ...]:
        """What keeps this rider from carrying, by name. A licence for another class of vehicle
        than the insured one counts as none."""
        if self.without_motor:
            return ()
        missing = []
        if not self.has_licence:
            missing.append(PaperKind.RIDING_LICENCE.value)
        if not self.insured:
            missing.append(PaperKind.MOTOR_INSURANCE.value)
        if self.has_licence and self.insured:
            fits = any(self.classes & set(allowed[vehicle.kind]) for vehicle in self.insured)
            if not fits:
                missing.append("licence_for_this_vehicle")
        return tuple(missing)
