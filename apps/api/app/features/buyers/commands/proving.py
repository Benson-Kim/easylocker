from datetime import datetime
from uuid import UUID, uuid4

from app.features.buyers.commands.entering import Entered, Entering, NotMatched, OpenVisit
from app.features.buyers.commands.throttle import CheckThrottle, Tries, WayInThrottle
from app.features.buyers.domain.phone_check import NOT_AGAIN_WITHIN, WORKS_FOR, PhoneCheck, Wish
from app.features.buyers.events import PHONE_CHECK_ASKED
from app.features.buyers.ports import (
    AuditTrail,
    CheckCodes,
    PhoneChecks,
    Tokens,
    Visits,
    WhatBuyersSee,
)
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, Outbox, Subject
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
        outbox: Outbox,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._entering = entering
        self._checks = checks
        self._codes = codes
        self._visits = visits
        self._tokens = tokens
        self._seen = seen
        self._outbox = outbox
        self._audit = audit

    def ask(
        self, opened: OpenVisit, wish: Wish, throttle: CheckThrottle, language: str | None = None
    ) -> None:
        newest = self._checks.newest_of(opened.parcel.id)
        if (
            newest is not None
            and newest.visit_id == opened.visit.id
            and self._was_just_asked(newest)
        ):
            return
        if throttle.may_ask(opened.parcel.number, from_the_way_in=False):
            self._add(opened.parcel.id, wish, language, visit_id=opened.visit.id)

    def ask_to_see(
        self,
        number: Secret,
        throttle: CheckThrottle,
        way_in: WayInThrottle,
        language: str | None = None,
    ) -> Secret:
        """For somebody whose number was locked by too many tries, theirs or of others. The same is
        done for a number that nobody has."""
        token, parcel = self._tokens.new(), self._entering.known(number)
        if way_in.is_closed_for(number) and throttle.may_ask(number, from_the_way_in=True):
            parcel_id = parcel.id if parcel else None
            self._add(parcel_id, Wish.SEE, language, token_hash=self._tokens.hash(token))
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
        parcel = self._entering.known_by_id(_parcel_of(check)) if check else None
        is_right = check is not None and self._is_right(check, code)
        if check is None or parcel is None or not is_right:
            return _not_matched(tries)
        tries.was_right()
        self._note(parcel.id, check)
        return self._entering.with_the_phone(parcel, current)

    def _add(
        self,
        parcel_id: UUID | None,
        wish: Wish,
        language: str | None,
        *,
        visit_id: UUID | None = None,
        token_hash: bytes | None = None,
    ) -> None:
        now = self._context.now()
        check = PhoneCheck(
            id=uuid4(),
            parcel_id=parcel_id,
            visit_id=visit_id,
            token_hash=token_hash,
            wish=wish,
            wrong_tries=0,
            expires_at=now + WORKS_FOR,
            used_at=None,
            created_at=now,
            updated_at=now,
            language=language,
        )
        self._checks.add(check)
        subject = Subject("phone_check", check.id)
        self._outbox.enqueue(PHONE_CHECK_ASKED, {}, subject=subject)
        facts = {"wish": wish.value, "from_the_way_in": visit_id is None}
        self._audit.record(AuditRecord("phone_check.asked", subject, facts))

    def _was_just_asked(self, check: PhoneCheck) -> bool:
        now = self._context.now()
        return self._is_live(check, now) and now < check.created_at + NOT_AGAIN_WITHIN

    def _is_live(self, check: PhoneCheck, now: datetime) -> bool:
        return check.is_live(now, self._seen.phone_corrected_at(_parcel_of(check)))

    def _is_right(self, check: PhoneCheck, code: Secret) -> bool:
        """A newer check has stopped this one. A check without a parcel is never right, and takes
        as much work to find that out."""
        now, newest = self._context.now(), self._checks.newest_of(_parcel_of(check))
        is_live = self._is_live(check, now)
        is_newest = newest is not None and newest.id == check.id
        is_right = self._codes.matches(check.id, code) and is_live and is_newest
        if is_right:
            check.was_right(now)
        else:
            check.was_wrong(now)
        self._checks.save(check)
        return is_right

    def _note(self, parcel_id: UUID, check: PhoneCheck) -> None:
        facts = {"wish": check.wish.value}
        self._audit.record(AuditRecord("phone_check.passed", Subject("parcel", parcel_id), facts))


def _parcel_of(check: PhoneCheck) -> UUID:
    return check.parcel_id or uuid4()


def _not_matched(tries: Tries) -> NotMatched | Refused:
    left = tries.was_wrong()
    return NotMatched(left) if isinstance(left, int) else Refused(left)
