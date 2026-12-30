from collections.abc import Collection
from datetime import datetime
from uuid import UUID, uuid4

from app.features.cases.domain.case import (
    Case,
    ClosedBecause,
    Entry,
    EntryKind,
    ProvedBy,
    Told,
)
from app.features.cases.domain.picture import NotAPictureError, Why, picture_from
from app.features.cases.ports import Cases, Photos, RulesInForce, Surroundings
from app.shared.errors import Conflict, NotFound, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.reference import reference_for
from app.shared.request_context import RequestContext


def not_taken(why: Why) -> ValidationFailed:
    if why == "large":
        return ValidationFailed("This photo is too large.", code="photo_large")
    if why == "broken":
        return ValidationFailed("This photo did not arrive whole.", code="photo_broken")
    return ValidationFailed(
        "This is no photo that we can show. Send a JPEG, PNG or WebP.", code="photo_kind"
    )


def belongs_to_them(case: Case, corrected_at: datetime | None) -> bool:
    """A corrected number belongs to another person, who learns nothing of what was said before."""
    return corrected_at is None or case.created_at >= corrected_at


class Telling:
    """The recipient of a parcel says what is wrong. The caller has let them in."""

    def __init__(
        self,
        context: RequestContext,
        cases: Cases,
        photos: Photos,
        rules: RulesInForce,
        around: Surroundings,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._cases = cases
        self._photos = photos
        self._rules = rules
        self._around = around
        self._audit = audit

    def keep_photo(self, parcel_id: UUID, visit_id: UUID, sent: bytes) -> UUID:
        try:
            picture = picture_from(sent)
        except NotAPictureError as found:
            raise not_taken(found.why) from None
        photo_id = uuid4()
        self._photos.keep(photo_id, parcel_id, visit_id, picture)
        return photo_id

    def open(
        self,
        parcel_id: UUID,
        visit_id: UUID,
        proved_by: ProvedBy,
        told: Told,
        photo_ids: Collection[UUID],
    ) -> None:
        now = self._context.now()
        self._close_what_another_said(parcel_id)
        reference = reference_for(str(uuid4())).replace(" ", "")
        case = Case.open(parcel_id, reference, told, proved_by, visit_id, self._read_by(now), now)
        if not self._cases.add(case):
            raise Conflict("There is a report about this parcel already.", code="report_open")
        self._write(case, EntryKind.OPENED, told.words, visit_id, photo_ids, before=case.version)
        self._around.opened(case)
        self._recorded("case.opened", case)

    def add(self, parcel_id: UUID, visit_id: UUID, words: str, photo_ids: Collection[UUID]) -> None:
        if not words and not photo_ids:
            raise ValidationFailed("Write something or add a photo.", code="words_needed")
        case, before = self._theirs(parcel_id)
        was_with_us = case.is_with_us
        case.heard_again(self._read_by(self._context.now()))
        self._write(case, EntryKind.ADDED, words, visit_id, photo_ids, before=before)
        if not was_with_us:
            self._around.waits_for_us(case)
        self._recorded("case.added", case)

    def disagree(self, parcel_id: UUID, visit_id: UUID) -> None:
        """Pressed twice it is said once."""
        case, before = self._theirs(parcel_id)
        if case.has_objected and case.is_with_us:
            return
        case.object(self._read_by(self._context.now()))
        self._write(case, EntryKind.OBJECTED, "", visit_id, (), before=before)
        self._around.waits_for_us(case)
        self._recorded("case.objected", case)

    def settle(self, parcel_id: UUID) -> None:
        """At any time: they found the parcel, or the answer is good."""
        case, before = self._theirs(parcel_id)
        if case.closed_at is not None:
            return
        entry = case.write(EntryKind.SETTLED, "", self._context.now())
        case.close(ClosedBecause.SETTLED, self._context.now())
        self._cases.save(case, before)
        self._cases.write(entry)
        self._around.rests(case)
        self._recorded("case.settled", case)

    def let_the_seller_see(self, parcel_id: UUID, *, may_see: bool) -> None:
        case, before = self._theirs(parcel_id)
        if case.seller_may_see is may_see:
            return
        case.show_the_seller(may_see, self._context.now())
        self._cases.save(case, before)
        self._recorded("case.shown_to_the_seller" if may_see else "case.hidden_again", case)

    def _write(
        self,
        case: Case,
        kind: EntryKind,
        words: str,
        visit_id: UUID,
        photo_ids: Collection[UUID],
        *,
        before: int,
    ) -> Entry:
        wanted = set(photo_ids)
        entry = case.write(kind, words, self._context.now(), photos=len(wanted))
        self._cases.save(case, before)
        self._cases.write(entry)
        if self._photos.attach(wanted, visit_id, entry) != len(wanted):
            raise NotFound("A photo is not here any more. Send it again.", code="photo_not_found")
        return entry

    def _theirs(self, parcel_id: UUID) -> tuple[Case, int]:
        case = self._cases.lock_newest(parcel_id)
        if case is None or not belongs_to_them(case, self._around.corrected_at(parcel_id)):
            raise NotFound("There is no report about this parcel.", code="no_report")
        return case, case.version

    def _close_what_another_said(self, parcel_id: UUID) -> None:
        case = self._cases.lock_open(parcel_id)
        if case is None or belongs_to_them(case, self._around.corrected_at(parcel_id)):
            return
        before = case.version
        case.close(ClosedBecause.ANOTHER_NUMBER, self._context.now())
        self._cases.save(case, before)
        self._around.rests(case)
        self._recorded("case.closed", case)

    def _read_by(self, now: datetime) -> datetime:
        return self._around.read_by(now, self._rules.at(now).working_days_to_read)

    def _recorded(self, action: str, case: Case) -> None:
        subject = Subject("case", case.id)
        self._audit.record(AuditRecord(action, subject, case.snapshot(), version=case.version))
