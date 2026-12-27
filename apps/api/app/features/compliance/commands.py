from dataclasses import dataclass, field
from uuid import UUID

from app.features.compliance.domain.kinds import CheckedHow, SubjectKind
from app.features.compliance.domain.paper import Paper, PaperFacts, Subject
from app.features.compliance.policy import CompliancePolicy
from app.features.compliance.ports import Calendar, Keepers, Papers, Subjects
from app.shared.errors import Forbidden, NotFound, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail
from app.shared.ports import Subject as AuditSubject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class AddPaper:
    subject_kind: SubjectKind
    subject_id: UUID
    facts: PaperFacts


@dataclass(frozen=True)
class PaperStep:
    paper_id: UUID
    version: int


@dataclass(frozen=True)
class EndPaper(PaperStep):
    reason: str = field(repr=False)


class PaperCommands:
    """One person writes a paper down, and another one checks it with whoever issued it."""

    def __init__(
        self,
        context: RequestContext,
        papers: Papers,
        subjects: Subjects,
        keepers: Keepers,
        calendar: Calendar,
        audit: AuditTrail,
        policy: CompliancePolicy,
    ) -> None:
        self._context = context
        self._papers = papers
        self._subjects = subjects
        self._keepers = keepers
        self._calendar = calendar
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.keep(self._context.actor)

    def add(self, command: AddPaper) -> Paper:
        self.permit()
        subject = self._subject(command.subject_kind, command.subject_id)
        paper = Paper.add(subject, command.facts, self._person(), self._context.now())
        self._papers.add(paper)
        self._record("compliance.paper_added", paper)
        return paper

    def check(self, step: PaperStep, how: CheckedHow) -> Paper:
        paper = self._at_version(step)
        subject = self._subject(paper.subject_kind, paper.subject_id)
        paper.check(
            subject,
            how,
            self._person(),
            self._calendar.today(),
            self._context.now(),
            number_is_free=self._papers.number_is_free(
                paper.facts.kind, paper.number_key, paper.subject_id
            ),
        )
        return self._saved(paper, step, "compliance.paper_checked")

    def confirm(self, step: PaperStep, how: CheckedHow) -> Paper:
        paper = self._at_version(step)
        paper.confirm(how, self._context.now())
        return self._saved(paper, step, "compliance.paper_confirmed")

    def refuse(self, command: EndPaper) -> Paper:
        paper = self._at_version(command)
        paper.refuse(command.reason, self._person(), self._context.now())
        return self._saved(paper, command, "compliance.paper_refused")

    def withdraw(self, command: EndPaper) -> Paper:
        paper = self._at_version(command)
        paper.withdraw(command.reason, self._person(), self._context.now())
        return self._saved(paper, command, "compliance.paper_withdrawn")

    def give_to(self, step: PaperStep, owner_id: UUID) -> Paper:
        paper = self._at_version(step)
        if not self._keepers.keeps_papers(owner_id):
            raise ValidationFailed("Choose somebody who keeps papers.", code="not_a_keeper")
        paper.give_to(owner_id, self._context.now())
        return self._saved(paper, step, "compliance.paper_given_to")

    def _subject(self, kind: SubjectKind, subject_id: UUID) -> Subject:
        found = self._subjects.find(kind, subject_id)
        if found is None:
            raise NotFound(
                "There is no such place, carrier or rider.", code="paper_subject_not_found"
            )
        return found

    def _at_version(self, step: PaperStep) -> Paper:
        self.permit()
        paper = self._papers.find_locked(step.paper_id)
        if paper is None:
            raise NotFound("Paper not found.")
        paper.require_version(step.version)
        return paper

    def _saved(self, paper: Paper, step: PaperStep, action: str) -> Paper:
        self._papers.save(paper, step.version)
        self._record(action, paper)
        return paper

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Forbidden("Only a person can keep papers.")
        return self._context.actor.id

    def _record(self, action: str, paper: Paper) -> None:
        about = AuditSubject("compliance_paper", paper.id)
        self._audit.record(AuditRecord(action, about, paper.snapshot(), version=paper.version))
