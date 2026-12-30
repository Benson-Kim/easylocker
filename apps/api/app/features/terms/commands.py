from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from app.features.terms.domain.terms import (
    Acceptance,
    Language,
    Terms,
    TermsStatus,
    TermsText,
)
from app.features.terms.events import TERMS_PUBLISHED
from app.features.terms.policy import TermsPolicy
from app.features.terms.ports import Sellers, TermsRules, TermsStore
from app.shared.errors import Conflict, Forbidden, NotFound
from app.shared.fresh import require_fresh_sign_in
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class WriteTerms:
    text: TermsText
    approved_reference: str = field(repr=False)
    starts_at: datetime | None = None


@dataclass(frozen=True)
class TermsDecision:
    terms_id: UUID
    version: int


@dataclass(frozen=True)
class AcceptTerms:
    """digest is that of the text on the screen, so nobody agrees to words they did not see."""

    terms_id: UUID
    language: Language
    digest: str


class TermsCommands:
    def __init__(
        self,
        context: RequestContext,
        terms: TermsStore,
        sellers: Sellers,
        rules: TermsRules,
        audit: AuditTrail,
        outbox: Outbox,
        policy: TermsPolicy,
    ) -> None:
        self._context = context
        self._terms = terms
        self._sellers = sellers
        self._rules = rules
        self._audit = audit
        self._outbox = outbox
        self._policy = policy

    def permit(self) -> None:
        self._policy.manage(self._context.actor)

    def permit_accepting(self) -> None:
        self._policy.accept(self._context.actor)

    def write(self, command: WriteTerms) -> Terms:
        self.permit()
        terms = Terms.write(
            command.text,
            command.approved_reference,
            command.starts_at,
            self._person(),
            self._context.now(),
        )
        self._terms.add(terms)
        self._record("terms.written", terms)
        return terms

    def publish(self, command: TermsDecision) -> Terms:
        self.permit()
        now = self._context.now()
        require_fresh_sign_in(self._context, self._rules.fresh_for(now))
        terms = self._at_version(command)
        number = self._terms.next_number()
        if self._terms.coming(now):
            raise Conflict(
                "Other terms wait for their start already. Withdraw them, or wait.",
                code="terms_coming",
            )
        has_others = self._terms.in_force(now) is not None
        notice = self._rules.notice(now) if has_others else timedelta(0)
        terms.publish(self._person(), number, notice, now)
        self._saved(terms, command, "terms.published")
        self._outbox.enqueue(TERMS_PUBLISHED, {}, subject=Subject("terms", terms.id))
        return terms

    def withdraw(self, command: TermsDecision) -> Terms:
        self.permit()
        terms = self._at_version(command)
        terms.withdraw(self._person(), self._context.now())
        self._saved(terms, command, "terms.withdrawn")
        return terms

    def accept(self, command: AcceptTerms) -> None:
        """Those in force, or those that come next. Saying yes twice changes nothing."""
        seller_id, now = self._policy.accept(self._context.actor), self._context.now()
        if not self._sellers.is_seller(seller_id):
            raise Forbidden("These terms are for sellers.")
        terms = self._terms.find_locked(command.terms_id)
        if terms is None or terms.status is not TermsStatus.PUBLISHED:
            raise NotFound("These terms were not found.")
        if terms.has_started(now) and self._terms.in_force(now) != terms.id:
            raise Conflict(
                "Newer terms are in force. Read those, and agree to them.", code="terms_replaced"
            )
        if command.digest != terms.text.digest(command.language):
            raise Conflict(
                "The text on your screen is not the one you would agree to. Load it again.",
                code="other_text",
            )
        acceptance = Acceptance(
            uuid4(),
            terms.id,
            seller_id,
            self._person(),
            command.language,
            command.digest,
            now,
        )
        if self._terms.accept(acceptance):
            facts = {"number": terms.number, "language": command.language.value}
            about = Subject("organisation", seller_id)
            self._audit.record(AuditRecord("terms.accepted", about, facts))

    def _at_version(self, command: TermsDecision) -> Terms:
        terms = self._terms.find_locked(command.terms_id)
        if terms is None:
            raise NotFound("These terms were not found.")
        terms.require_version(command.version)
        return terms

    def _saved(self, terms: Terms, command: TermsDecision, action: str) -> None:
        self._terms.save(terms, command.version)
        self._record(action, terms)

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Forbidden("Only a person can do this.")
        return self._context.actor.id

    def _record(self, action: str, terms: Terms) -> None:
        about = Subject("terms", terms.id)
        self._audit.record(AuditRecord(action, about, terms.snapshot(), version=terms.version))
