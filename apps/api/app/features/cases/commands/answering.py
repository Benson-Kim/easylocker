from datetime import datetime
from uuid import UUID

from app.features.cases.domain.case import Case, Entry, EntryKind, refuse_links_in
from app.features.cases.policy import CasePolicy
from app.features.cases.ports import Cases, RulesInForce, Surroundings
from app.shared.errors import NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class Answering:
    """A person of support reads what a buyer said, asks and answers."""

    def __init__(
        self,
        context: RequestContext,
        cases: Cases,
        rules: RulesInForce,
        around: Surroundings,
        audit: AuditTrail,
        policy: CasePolicy,
    ) -> None:
        self._context = context
        self._cases = cases
        self._rules = rules
        self._around = around
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.answer(self._context.actor)

    def looked_at(self, case_id: UUID) -> None:
        """It holds private words, so it is written down who saw them. The first look of somebody
        who can answer tells the buyer that a person has read it."""
        self._policy.read(self._context.actor)
        case = self._locked(case_id)
        before = case.version
        if case.read(self._context.now()):
            self._cases.save(case, before)
        self._recorded("case.read", case)

    def looked_at_photo(self, case_id: UUID, photo_id: UUID) -> None:
        self._policy.read(self._context.actor)
        subject = Subject("case_photo", photo_id)
        self._audit.record(AuditRecord("case.photo_seen", subject, {"case_id": str(case_id)}))

    def ask(self, case_id: UUID, version: int, question: str) -> None:
        self.permit()
        case = self._locked(case_id, version)
        case.ask(self._waits_until())
        entry = self._said(case, EntryKind.QUESTION, question, version)
        self._around.asked(case, entry)
        self._around.rests(case)
        self._recorded("case.asked", case)

    def answer(self, case_id: UUID, version: int, answer: str) -> None:
        self.permit()
        case = self._locked(case_id, version)
        case.answer(self._person(), self._waits_until())
        entry = self._said(case, EntryKind.ANSWER, answer, version)
        self._around.answered(case, entry)
        self._around.rests(case)
        self._recorded("case.answered", case)

    def move_on(self, case_id: UUID) -> bool:
        now, case = self._context.now(), self._locked(case_id)
        before = case.version
        read_by = self._around.read_by(now, self._rules.at(now).working_days_to_read)
        if not case.move_on(read_by, now):
            return False
        self._cases.save(case, before)
        if case.is_with_us:
            self._around.waits_for_us(case)
        self._recorded("case.moved_on", case)
        return True

    def _said(self, case: Case, kind: EntryKind, text: str, before: int) -> Entry:
        refuse_links_in(text)
        entry = case.write(kind, text, self._context.now(), by=self._person())
        self._cases.save(case, before)
        self._cases.write(entry)
        return entry

    def _waits_until(self) -> datetime:
        now = self._context.now()
        return now + self._rules.at(now).waits_for

    def _locked(self, case_id: UUID, version: int | None = None) -> Case:
        found = self._cases.lock(case_id)
        if found is None:
            raise NotFound("Case not found.")
        if version is not None:
            found.require_version(version)
        return found

    def _person(self) -> UUID:
        person = self._context.actor.id
        if person is None:
            raise Unauthenticated
        return person

    def _recorded(self, action: str, case: Case) -> None:
        subject = Subject("case", case.id)
        self._audit.record(AuditRecord(action, subject, case.snapshot(), version=case.version))
