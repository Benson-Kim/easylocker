from collections.abc import Collection
from uuid import UUID

from app.features.custody.domain.correction import Correction
from app.features.custody.domain.exception import (
    HOLDER_OBJECTS,
    SELLER_DID_NOT_ASK,
    CustodyException,
    ExceptionKind,
)
from app.features.custody.ports import Answering, Corrections, Exceptions, RulesInForce
from app.shared.errors import Conflict, Forbidden, NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class Objecting:
    """Somebody says that what our staff wrote down about them is not true. A task then waits for
    a person who had no part in it."""

    def __init__(
        self,
        context: RequestContext,
        corrections: Corrections,
        exceptions: Exceptions,
        answering: Answering,
        rules: RulesInForce,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._corrections = corrections
        self._exceptions = exceptions
        self._answering = answering
        self._rules = rules
        self._audit = audit

    def permit(self, correction_id: UUID) -> None:
        self._put_down_to_them(correction_id)

    def never_had_it(self, correction_id: UUID) -> None:
        """Only for whoever answers for the parcel since that correction."""
        correction = self._put_down_to_them(correction_id)
        who = self._context.actor.id
        self._open(correction.parcel_id, correction.id, HOLDER_OBJECTS, about=who)
        self._audit.record(
            AuditRecord(
                "custody.correction_objected",
                Subject("custody_correction", correction.id),
                correction.snapshot(),
                version=correction.version,
            )
        )

    def _put_down_to_them(self, correction_id: UUID) -> Correction:
        person = self._context.actor.id
        if person is None:
            raise Unauthenticated
        correction = self._corrections.lock(correction_id)
        if (
            correction is None
            or correction.applied_at is None
            or person not in self._answering.of(correction.to_holder)
        ):
            raise NotFound("Correction not found.")
        return correction

    def did_not_ask(self, parcel_id: UUID, leg_id: UUID, sent_back_by: UUID | None) -> None:
        """The seller about a way back that our staff planned in their name."""
        self._open(parcel_id, leg_id, SELLER_DID_NOT_ASK, about=sent_back_by)

    def _open(
        self, parcel_id: UUID, said_about: UUID, what: str, *, about: UUID | None = None
    ) -> None:
        """An objection is a hand-over that one side does not confirm."""
        now = self._context.now()
        task = CustodyException.open(
            ExceptionKind.UNCONFIRMED,
            now,
            parcel_id=parcel_id,
            device_event_ids=(said_about,),
            detail=what,
            due_at=now + self._rules.at(now).decide_within,
            person_id=about,
        )
        if not self._exceptions.add(task):
            raise Conflict("You told us already. Somebody looks at it.", code="already_said")


def require_third_person(person: UUID, had_a_part: Collection[UUID | None]) -> None:
    if person in had_a_part:
        raise Forbidden(
            "Somebody who had no part in it has to look at this.", code="third_person_needed"
        )
