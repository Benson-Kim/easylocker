from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, and_, select, true, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.claims.domain.claim import Answer, AtBooking, Claim, Clocks, Paid
from app.features.claims.domain.kinds import (
    UNDECIDED,
    ClaimKind,
    ClaimStatus,
    ClaimStep,
    LookBecause,
    NoLimit,
    NotPaid,
    Part,
    Side,
    TermsOf,
)
from app.features.claims.tables import ClaimNoteRow, ClaimPaymentRow, ClaimRow
from app.features.settings.queries import (
    CLAIMS_ALARM_AFTER_DAYS,
    CLAIMS_DECIDE_WITHIN_DAYS,
    CLAIMS_MISSING_AFTER_HOURS,
    CLAIMS_PAY_WITHIN_DAYS,
    CLAIMS_SELLERS_TELL_WITHIN_DAYS,
    CLAIMS_WALL_AFTER_DAYS,
    STAFF_FRESH_MINUTES,
    SqlSettingValues,
)
from app.shared.errors import Conflict
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


class SqlClaims:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, claim: Claim) -> bool:
        booked = claim.booked
        row = ClaimRow(
            id=claim.id,
            organisation_id=claim.seller_id,
            parcel_id=claim.parcel_id,
            told_by=claim.told_by.value,
            declared_value=booked.declared,
            limit_at_booking=booked.limit,
            price_paid=booked.price,
            currency=booked.currency,
            terms_id=booked.terms_id,
            is_sealed=booked.is_sealed,
            version=claim.version,
            created_at=claim.created_at,
            **_changing_columns(claim),
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            return False
        return True

    def lock(self, claim_id: UUID) -> Claim | None:
        return self._one(ClaimRow.id == claim_id)

    def lock_for(self, parcel_id: UUID) -> Claim | None:
        return self._one(ClaimRow.parcel_id == parcel_id)

    def save(self, claim: Claim, expected_version: int) -> None:
        update_versioned(
            self._session,
            ClaimRow,
            claim.id,
            expected_version=expected_version,
            new_version=claim.version,
            values=_changing_columns(claim),
            reach=ClaimRow.id == claim.id,
        )

    def note(
        self, claim: Claim, step: ClaimStep, by: UUID | None, text: str | None, side: Side | None
    ) -> None:
        self._session.add(
            ClaimNoteRow(
                id=uuid4(),
                claim_id=claim.id,
                step=step.value,
                side=side.value if side else None,
                by=by,
                text=text,
                created_at=claim.updated_at,
            )
        )
        self._session.flush()

    def add_payment(self, claim: Claim, paid: Paid) -> None:
        row = ClaimPaymentRow(
            id=uuid4(),
            claim_id=claim.id,
            part=paid.part.value,
            reference=paid.reference,
            paid_at=paid.paid_at,
            paid_by=paid.by,
            created_at=claim.updated_at,
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise Conflict(
                "This reference paid something else already.", code="reference_used"
            ) from None

    def overdue(self, now: datetime, limit: int) -> Sequence[UUID]:
        row = ClaimRow
        due = and_(row.due_at <= now, row.chased_for.is_distinct_from(row.due_at))
        first = within(select(row.id), row, due).order_by(row.due_at, row.id).limit(limit)
        found = self._session.scalars(first.with_for_update(skip_locked=True)).all()
        mine = row.id.in_(found)
        self._session.execute(
            within(update(row), row, mine)
            .values(chased_for=row.due_at)
            .execution_options(synchronize_session=False)
        )
        return found

    def undecided_by_system(self, after: UUID | None, limit: int) -> Sequence[UUID]:
        row = ClaimRow
        mine = and_(
            row.told_by == Side.SYSTEM.value,
            row.status.in_([status.value for status in UNDECIDED]),
            row.id > after if after else true(),
        )
        statement = within(select(row.id), row, mine).order_by(row.id).limit(limit)
        return self._session.scalars(statement).all()

    def _one(self, which: ColumnElement[bool]) -> Claim | None:
        statement = within(select(ClaimRow), ClaimRow, which).with_for_update()
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return self._to_claim(row) if row else None

    def _to_claim(self, row: ClaimRow) -> Claim:
        payment = ClaimPaymentRow
        its = within(select(payment), payment, payment.claim_id == row.id)
        paid = self._session.scalars(its.order_by(payment.part)).all()
        return Claim(
            id=row.id,
            parcel_id=row.parcel_id,
            seller_id=row.organisation_id,
            kind=ClaimKind(row.kind),
            told_by=Side(row.told_by),
            told_at=row.told_at,
            booked=AtBooking(
                row.declared_value,
                row.limit_at_booking,
                row.price_paid,
                row.currency,
                row.terms_id,
                row.is_sealed,
            ),
            status=ClaimStatus(row.status),
            wall_at=row.wall_at,
            alarm_at=row.alarm_at,
            version=row.version,
            created_at=row.created_at,
            updated_at=row.updated_at,
            incident_id=row.incident_id,
            papers_at=row.papers_at,
            decide_by=row.decide_by,
            answer=_to_answer(row),
            goods=row.goods,
            price=row.price,
            prepared_by=row.prepared_by,
            decided_by=row.decided_by,
            second_by=row.second_by,
            decided_at=row.decided_at,
            pay_by=row.pay_by,
            had_a_part=tuple(row.had_a_part),
            paid=tuple(
                Paid(Part(one.part), one.reference, one.paid_at, one.paid_by) for one in paid
            ),
            look_because=LookBecause(row.look_because) if row.look_because else None,
        )


class RulesFromSettings:
    def __init__(self, session: Session) -> None:
        self._values = SqlSettingValues(session)

    def clocks(self, now: datetime) -> Clocks:
        days = (
            CLAIMS_DECIDE_WITHIN_DAYS,
            CLAIMS_PAY_WITHIN_DAYS,
            CLAIMS_ALARM_AFTER_DAYS,
            CLAIMS_WALL_AFTER_DAYS,
        )
        return Clocks(*(timedelta(days=self._values.value(key, now)) for key in days))

    def missing_after(self, now: datetime) -> timedelta:
        return timedelta(hours=self._values.value(CLAIMS_MISSING_AFTER_HOURS, now))

    def sellers_may_tell_for(self, now: datetime) -> timedelta:
        return timedelta(days=self._values.value(CLAIMS_SELLERS_TELL_WITHIN_DAYS, now))

    def fresh_for(self, now: datetime) -> timedelta:
        return timedelta(minutes=self._values.value(STAFF_FRESH_MINUTES, now))


def _changing_columns(claim: Claim) -> dict[str, Any]:
    answer = claim.answer
    return {
        "kind": claim.kind.value,
        "told_at": claim.told_at,
        "status": claim.status.value,
        "wall_at": claim.wall_at,
        "alarm_at": claim.alarm_at,
        "due_at": claim.due_at(),
        "incident_id": claim.incident_id,
        "papers_at": claim.papers_at,
        "decide_by": claim.decide_by,
        "proven_value": answer.proven if answer else None,
        "not_paid": answer.not_paid.value if answer and answer.not_paid else None,
        "no_limit": answer.no_limit.value if answer and answer.no_limit else None,
        "terms_of": answer.terms_of.value if answer else None,
        "carrier_terms": answer.carrier_terms if answer else None,
        "reason": answer.reason if answer else None,
        "evidence": answer.evidence if answer else None,
        "goods": claim.goods,
        "price": claim.price,
        "prepared_by": claim.prepared_by,
        "decided_by": claim.decided_by,
        "second_by": claim.second_by,
        "decided_at": claim.decided_at,
        "pay_by": claim.pay_by,
        "had_a_part": list(claim.had_a_part),
        "look_because": claim.look_because.value if claim.look_because else None,
        "updated_at": claim.updated_at,
    }


def _to_answer(row: ClaimRow) -> Answer | None:
    if row.proven_value is None or row.terms_of is None or row.reason is None:
        return None
    return Answer(
        proven=row.proven_value,
        not_paid=NotPaid(row.not_paid) if row.not_paid else None,
        no_limit=NoLimit(row.no_limit) if row.no_limit else None,
        terms_of=TermsOf(row.terms_of),
        reason=row.reason,
        evidence=row.evidence,
        carrier_terms=row.carrier_terms,
    )
