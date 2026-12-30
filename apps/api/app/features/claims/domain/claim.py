from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from app.features.claims.domain.kinds import (
    UNDECIDED,
    ClaimKind,
    ClaimStatus,
    LookBecause,
    NoLimit,
    NotPaid,
    Part,
    Side,
    TermsOf,
)
from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class AtBooking:
    """What was agreed when the parcel was booked. Later changes of the limit, the price or the
    terms do not reach it."""

    declared: Decimal | None
    limit: Decimal | None
    price: Decimal
    currency: str
    terms_id: UUID | None
    is_sealed: bool


@dataclass(frozen=True)
class Clocks:
    decide_within: timedelta
    pay_within: timedelta
    alarm_after: timedelta
    wall_after: timedelta


@dataclass(frozen=True)
class Answer:
    """What one person proposes. Text and evidence stay with the claim, never in the audit trail."""

    proven: Decimal
    not_paid: NotPaid | None
    no_limit: NoLimit | None
    terms_of: TermsOf
    reason: str = field(repr=False)
    evidence: str | None = field(default=None, repr=False)
    carrier_terms: str | None = None

    def __post_init__(self) -> None:
        if self.not_paid and self.no_limit:
            raise ValidationFailed("Either it is paid without a limit or it is not paid.")
        needs_proof = self.no_limit or self.not_paid in (
            NotPaid.REFUSED_GOODS,
            NotPaid.FALSE_CONTENTS,
        )
        if needs_proof and not self.evidence:
            raise ValidationFailed(
                "Say where the evidence for this is kept.", code="evidence_needed"
            )
        if (self.terms_of is TermsOf.CARRIER) is not (self.carrier_terms is not None):
            raise ValidationFailed(
                "Name the carrier's terms when they decide, and only then.",
                code="carrier_terms_needed",
            )

    def goods(self, booked: AtBooking) -> Decimal:
        """The lowest of what was proven, what was declared and the limit at booking."""
        if self.not_paid:
            return ZERO
        tops = [self.proven]
        if booked.declared is not None:
            tops.append(booked.declared)
        if booked.limit is not None and self.no_limit is None:
            tops.append(booked.limit)
        return min(tops)

    def price(self, booked: AtBooking) -> Decimal:
        return ZERO if self.not_paid else booked.price


@dataclass(frozen=True)
class Paid:
    part: Part
    reference: str
    paid_at: datetime
    by: UUID | None


@dataclass
class Claim:
    """One for a parcel, for ever, however many people say that something is wrong. So nobody is
    paid twice for the same goods."""

    id: UUID
    parcel_id: UUID
    seller_id: UUID
    kind: ClaimKind
    told_by: Side
    told_at: datetime
    booked: AtBooking
    status: ClaimStatus
    wall_at: datetime
    alarm_at: datetime
    version: int
    created_at: datetime
    updated_at: datetime
    incident_id: UUID | None = None
    papers_at: datetime | None = None
    decide_by: datetime | None = None
    answer: Answer | None = None
    goods: Decimal | None = None
    price: Decimal | None = None
    prepared_by: UUID | None = None
    decided_by: UUID | None = None
    second_by: UUID | None = None
    decided_at: datetime | None = None
    pay_by: datetime | None = None
    had_a_part: tuple[UUID, ...] = ()
    paid: tuple[Paid, ...] = ()
    look_because: LookBecause | None = None

    @classmethod
    def tell(
        cls,
        parcel_id: UUID,
        seller_id: UUID,
        kind: ClaimKind,
        side: Side,
        booked: AtBooking,
        clocks: Clocks,
        now: datetime,
        incident_id: UUID | None = None,
    ) -> "Claim":
        return cls(
            id=uuid4(),
            parcel_id=parcel_id,
            seller_id=seller_id,
            kind=kind,
            told_by=side,
            told_at=now,
            booked=booked,
            status=ClaimStatus.OPEN,
            wall_at=now + clocks.wall_after,
            alarm_at=now + clocks.alarm_after,
            version=1,
            created_at=now,
            updated_at=now,
            incident_id=incident_id,
        )

    @property
    def is_owners_matter(self) -> bool:
        return self.answer is not None and self.answer.no_limit is not None

    @property
    def people(self) -> frozenset[UUID]:
        """Who prepared or decided it, also before an objection. None of them pays."""
        now = (self.prepared_by, self.decided_by, self.second_by)
        return frozenset((*self.had_a_part, *(one for one in now if one)))

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def tell_again(self, kind: ClaimKind, side: Side, clocks: Clocks, now: datetime) -> None:
        """Somebody else, or the same person with something new. What was closed or refused opens
        again. What was paid stays paid, and somebody looks. Once a person said it, it is theirs,
        and does not end by itself any more."""
        if self.told_by is Side.SYSTEM and side is not Side.SYSTEM:
            self.told_by = side
            if self.status is ClaimStatus.OPEN:
                self.kind = kind
        if self.status is ClaimStatus.CLOSED:
            self.kind, self.told_by, self.told_at = kind, side, now
            self.wall_at, self.alarm_at = now + clocks.wall_after, now + clocks.alarm_after
            self._start_over(now)
        elif self.status is ClaimStatus.REFUSED:
            self.object(clocks, now)
            return
        elif self.status in (ClaimStatus.PAID, ClaimStatus.APPROVED):
            self.look_because = LookBecause.TOLD_AFTER_PAYMENT
        self._touch(now)

    def papers_complete(self, clocks: Clocks, now: datetime) -> None:
        self._require(ClaimStatus.OPEN)
        self.status, self.papers_at = ClaimStatus.READY, now
        self.decide_by = min(now + clocks.decide_within, self.wall_at)
        self._touch(now)

    def prepare(self, answer: Answer, by: UUID, now: datetime) -> None:
        self._require(ClaimStatus.READY)
        if by in self.had_a_part:
            raise _others()
        self.answer, self.prepared_by = answer, by
        self.goods, self.price = answer.goods(self.booked), answer.price(self.booked)
        self.status = ClaimStatus.PREPARED
        self._touch(now)

    def send_back(self, by: UUID, now: datetime) -> None:
        """The one who decides does not agree. Somebody prepares it anew."""
        self._require(ClaimStatus.PREPARED, ClaimStatus.HALF_DECIDED)
        if by == self.prepared_by:
            raise _second_person()
        self.status, self.decided_by = ClaimStatus.READY, None
        self._no_answer()
        self._touch(now)

    def decide(self, by: UUID, clocks: Clocks, now: datetime) -> None:
        """Never by who prepared it. An owner's matter takes two who decide."""
        self._require(ClaimStatus.PREPARED, ClaimStatus.HALF_DECIDED)
        if by in (self.prepared_by, self.decided_by):
            raise _second_person()
        if by in self.had_a_part:
            raise _others()
        if self.is_owners_matter and self.status is ClaimStatus.PREPARED:
            self.status, self.decided_by = ClaimStatus.HALF_DECIDED, by
            self._touch(now)
            return
        if self.status is ClaimStatus.HALF_DECIDED:
            self.second_by = by
        else:
            self.decided_by = by
        refused = self.answer is not None and self.answer.not_paid is not None
        self.status = ClaimStatus.REFUSED if refused else ClaimStatus.APPROVED
        self.decided_at = now
        self.pay_by = None if refused else max(now, min(now + clocks.pay_within, self.wall_at))
        if not refused and not self.left():
            self.status = ClaimStatus.PAID
        self._touch(now)

    def object(self, clocks: Clocks, now: datetime) -> None:
        """The claimant does not accept a refusal, or the amount before it is paid. People without
        a part in the first answer decide again."""
        if self.paid:
            raise Conflict("This was paid already. Call us.", code="already_paid")
        self._require(ClaimStatus.REFUSED, ClaimStatus.APPROVED)
        self.had_a_part = tuple(sorted(self.people, key=str))
        self.status = ClaimStatus.READY
        self.decide_by = min(now + clocks.decide_within, max(self.wall_at, now))
        self.decided_by = self.second_by = None
        self.decided_at = self.pay_by = None
        self._no_answer()
        self._touch(now)

    def found(self, now: datetime) -> None:
        """The parcel turned up. What nobody decided ends, and what was decided needs a look."""
        if self.status in UNDECIDED:
            self._no_answer()
            self.decided_by = None
            self.status = ClaimStatus.CLOSED
        elif self.status in (ClaimStatus.APPROVED, ClaimStatus.PAID):
            self.look_because = LookBecause.FOUND_AFTER_DECISION
        self._touch(now)

    def close(self, now: datetime) -> None:
        """The claimant took it back."""
        if self.status not in UNDECIDED:
            raise _wrong_status(self.status)
        self._no_answer()
        self.decided_by = None
        self.status = ClaimStatus.CLOSED
        self._touch(now)

    def left(self) -> dict[Part, Decimal]:
        """What is still to be paid."""
        if self.status is not ClaimStatus.APPROVED:
            return {}
        amounts = {Part.GOODS: self.goods or ZERO, Part.PRICE: self.price or ZERO}
        done = {one.part for one in self.paid}
        return {part: amount for part, amount in amounts.items() if amount and part not in done}

    def was_paid(self, paid: Paid, *, in_doubt: bool, now: datetime) -> bool:
        """The money has left, so this is written down whatever else is true. False when it was
        written down before."""
        same = next((one for one in self.paid if one.part is paid.part), None)
        if same is not None:
            if same.reference == paid.reference:
                return False
            raise Conflict(
                "This part was paid under another reference. Look at both.",
                code="paid_already",
            )
        is_wrong = in_doubt or paid.part not in self.left()
        self.paid = (*self.paid, paid)
        if is_wrong:
            self.look_because = LookBecause.PAID_IN_DOUBT
        if self.status is ClaimStatus.APPROVED and not self.left():
            self.status = ClaimStatus.PAID
        self._touch(now)
        return True

    def require_other_payer(self, by: UUID) -> None:
        if by in self.people:
            raise Forbidden(
                "Whoever prepared or decided a claim does not pay it.", code="other_person_pays"
            )

    def looked(self, by: UUID, now: datetime) -> None:
        if self.look_because is None:
            raise Conflict("There is nothing to look at.", code="nothing_to_look_at")
        payers = {one.by for one in self.paid}
        if by in self.people | payers:
            raise _others()
        self.look_because = None
        self._touch(now)

    def due_at(self) -> datetime | None:
        """When somebody should have done the next thing."""
        if self.status in (ClaimStatus.READY, ClaimStatus.PREPARED, ClaimStatus.HALF_DECIDED):
            return min(self.decide_by or self.alarm_at, self.alarm_at)
        if self.status is ClaimStatus.APPROVED:
            return min(self.pay_by or self.alarm_at, self.wall_at)
        return self.alarm_at if self.status is ClaimStatus.OPEN else None

    def snapshot(self) -> dict[str, Any]:
        answer = self.answer
        return {
            "parcel_id": str(self.parcel_id),
            "kind": self.kind.value,
            "status": self.status.value,
            "goods": str(self.goods) if self.goods is not None else None,
            "price": str(self.price) if self.price is not None else None,
            "refused_because": answer.not_paid.value if answer and answer.not_paid else None,
            "no_limit": answer.no_limit.value if answer and answer.no_limit else None,
            "terms_of": answer.terms_of.value if answer else None,
            "look_because": self.look_because.value if self.look_because else None,
        }

    def _start_over(self, now: datetime) -> None:
        self.status = ClaimStatus.OPEN
        self.papers_at = self.decide_by = self.decided_at = self.pay_by = None
        self.prepared_by = self.decided_by = self.second_by = None
        self._no_answer()

    def _no_answer(self) -> None:
        self.answer = self.goods = self.price = None
        self.prepared_by = None

    def _require(self, *allowed: ClaimStatus) -> None:
        if self.status not in allowed:
            raise _wrong_status(self.status)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


def _wrong_status(status: ClaimStatus) -> Conflict:
    return Conflict(
        "This is not possible for this claim now.",
        code="claim_status",
        details={"status": status.value},
    )


def _second_person() -> Forbidden:
    return Forbidden("Somebody else has to decide about this.", code="second_person_needed")


def _others() -> Forbidden:
    return Forbidden(
        "Somebody who had no part in it has to look at this.", code="third_person_needed"
    )
