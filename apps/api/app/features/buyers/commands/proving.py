from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

from app.features.buyers.commands.entering import Entered, Entering, NotMatched, OpenVisit
from app.features.buyers.commands.throttle import CheckThrottle, Tries, WayInThrottle
from app.features.buyers.domain.phone_check import NOT_AGAIN_WITHIN, WORKS_FOR, PhoneCheck, Wish
from app.features.buyers.ports import (
    AuditTrail,
    CheckCodes,
    KnownParcel,
    PhoneChecks,
    TellsRecipients,
    Tokens,
    Visits,
    WhatBuyersSee,
)
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


class Proving:
    """Shows that whoever is at the page holds the recipient's phone. Nothing they get back says
    whether a message was sent."""

    def __init__(
        self,
        context: RequestContext,
        entering: Entering,
        checks: PhoneChecks,
        codes: CheckCodes,
        visits: Visits,
        tokens: Tokens,
        seen: WhatBuyersSee,
        tells: TellsRecipients,
        audit: AuditTrail,
        tell_staff: Callable[[], None],
    ) -> None:
        self._context = context
        self._entering = entering
        self._checks = checks
        self._codes = codes
        self._visits = visits
        self._tokens = tokens
        self._seen = seen
        self._tells = tells
        self._audit = audit
        self._tell_staff = tell_staff

    def ask(self, opened: OpenVisit, wish: Wish, throttle: CheckThrottle) -> None:
        newest = self._checks.newest_of(opened.parcel.id)
        if (
            newest is not None
            and newest.visit_id == opened.visit.id
            and self._was_just_asked(newest)
        ):
            return
        self._send(opened.parcel, wish, throttle, visit_id=opened.visit.id)

    def ask_to_see(self, number: Secret, throttle: CheckThrottle, way_in: WayInThrottle) -> Secret:
        """For somebody whose number was locked by too many tries, theirs or of others."""
        token = self._tokens.new()
        parcel = self._entering.known(number)
        if parcel is not None and way_in.is_closed_for(number):
            self._send(parcel, Wish.SEE, throttle, token_hash=self._tokens.hash(token))
        return token

    def answer(
        self, opened: OpenVisit, code: Secret, throttle: CheckThrottle
    ) -> Entered | NotMatched | Refused:
        tries = throttle.answers_of(str(opened.visit.id))
        tries.spend()
        check = self._checks.newest_of(opened.parcel.id)
        if check is None or check.visit_id != opened.visit.id or not self._is_right(check, code):
            return _not_matched(tries)
        tries.was_right()
        now = self._context.now()
        opened.visit.phone_was_checked(now)
        self._visits.save(opened.visit)
        self._note(opened.parcel.id, check)
        return Entered(opened.visit.standing)

    def answer_to_see(
        self, token: Secret, code: Secret, throttle: CheckThrottle, current: Secret | None
    ) -> Entered | NotMatched | Refused:
        asked = self._tokens.hash(token)
        tries = throttle.answers_of(asked.hex())
        tries.spend()
        check = self._checks.with_token(asked)
        parcel = self._entering.known_by_id(check.parcel_id) if check else None
        if check is None or parcel is None or not self._is_right(check, code):
            return _not_matched(tries)
        tries.was_right()
        self._note(parcel.id, check)
        return self._entering.with_the_phone(parcel, current)

    def _send(
        self,
        parcel: KnownParcel,
        wish: Wish,
        throttle: CheckThrottle,
        *,
        visit_id: UUID | None = None,
        token_hash: bytes | None = None,
    ) -> None:
        if not throttle.may_send(parcel.id, from_the_way_in=visit_id is None):
            if throttle.is_time_to_tell_staff():
                self._tell_staff()
            return
        now = self._context.now()
        check = PhoneCheck(
            id=uuid4(),
            parcel_id=parcel.id,
            visit_id=visit_id,
            token_hash=token_hash,
            wish=wish,
            wrong_tries=0,
            expires_at=now + WORKS_FOR,
            used_at=None,
            created_at=now,
            updated_at=now,
        )
        self._checks.add(check)
        self._tells.phone_check(parcel.id, check.id, wish)
        facts = {"wish": wish.value, "from_the_way_in": visit_id is None}
        self._audit.record(AuditRecord("phone_check.asked", Subject("parcel", parcel.id), facts))

    def _was_just_asked(self, check: PhoneCheck) -> bool:
        now = self._context.now()
        return self._is_live(check, now) and now < check.created_at + NOT_AGAIN_WITHIN

    def _is_live(self, check: PhoneCheck, now: datetime) -> bool:
        return check.is_live(now, self._seen.phone_corrected_at(check.parcel_id))

    def _is_right(self, check: PhoneCheck, code: Secret) -> bool:
        """A newer check has stopped this one."""
        now, newest = self._context.now(), self._checks.newest_of(check.parcel_id)
        if newest is None or newest.id != check.id or not self._is_live(check, now):
            return False
        is_right = self._codes.matches(check.id, code)
        if is_right:
            check.was_right(now)
        else:
            check.was_wrong(now)
        self._checks.save(check)
        return is_right

    def _note(self, parcel_id: UUID, check: PhoneCheck) -> None:
        facts = {"wish": check.wish.value}
        self._audit.record(AuditRecord("phone_check.passed", Subject("parcel", parcel_id), facts))


def _not_matched(tries: Tries) -> NotMatched | Refused:
    left = tries.was_wrong()
    return NotMatched(left) if isinstance(left, int) else Refused(left)
