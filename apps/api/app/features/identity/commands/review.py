from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.features.identity.domain.document import Document
from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.organisation import Decision, Organisation
from app.features.identity.domain.roles import OrganisationKind
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import (
    DecisionLog,
    Documents,
    Memberships,
    Organisations,
    RecordedDecision,
)
from app.shared.errors import Conflict, NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


@dataclass(frozen=True)
class DecideOnSeller:
    organisation_id: UUID
    version: int
    decision: Decision
    reason: str = field(repr=False)


@dataclass(frozen=True)
class ReviewDocument:
    organisation_id: UUID
    document_id: UUID
    version: int
    accepted: bool


class SellerReviews:
    """What the operations team decides about sellers. Nobody decides about a business they
    belong to, or lets in one that they registered."""

    def __init__(
        self,
        context: RequestContext,
        organisations: Organisations,
        memberships: Memberships,
        documents: Documents,
        decisions: DecisionLog,
        audit: AuditTrail,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._organisations = organisations
        self._memberships = memberships
        self._documents = documents
        self._decisions = decisions
        self._audit = audit
        self._policy = policy

    def permit(self, organisation_id: UUID, decision: Decision) -> None:
        scope = self._policy.decide_on_sellers(self._context.actor, decision)
        self._require_seller(self._organisations.find(scope, organisation_id))

    def permit_document_review(self, organisation_id: UUID) -> None:
        scope = self._policy.review_sellers(self._context.actor)
        self._require_seller(self._organisations.find(scope, organisation_id))

    def decide(self, command: DecideOnSeller) -> Organisation:
        scope = self._policy.decide_on_sellers(self._context.actor, command.decision)
        reviewer, now = self._reviewer(command.organisation_id), self._context.now()
        seller = self._locked_seller(scope, command.organisation_id)
        seller.decide(command.decision, command.version, reviewer, now)
        if not self._organisations.save_unless_tax_id_held(scope, seller, command.version):
            raise Conflict(
                "Another active seller already has this tax number. Compare the two before you"
                " decide.",
                code="tax_number_in_use",
            )
        self._decisions.add(
            RecordedDecision(
                id=uuid4(),
                organisation_id=seller.id,
                organisation_version=seller.version,
                decision=command.decision,
                reason=command.reason,
                decided_by=reviewer,
                created_at=now,
            )
        )
        self._audit.record(
            AuditRecord(
                f"organisation.{command.decision.value}",
                Subject("organisation", seller.id),
                seller.snapshot(),
                version=seller.version,
            )
        )
        return seller

    def review_document(self, command: ReviewDocument) -> Document:
        scope = self._policy.review_sellers(self._context.actor)
        reviewer, now = self._reviewer(command.organisation_id), self._context.now()
        self._require_seller(self._organisations.find(scope, command.organisation_id))
        document = self._documents.find_locked(command.organisation_id, command.document_id)
        if document is None:
            raise NotFound("Document not found.")
        if command.accepted:
            document.accept(command.version, reviewer, now)
        else:
            document.reject(command.version, reviewer, now)
        self._documents.save(document, command.version)
        self._audit.record(
            AuditRecord(
                "document.reviewed",
                Subject("document", document.id),
                document.snapshot(),
                version=document.version,
            )
        )
        return document

    def _reviewer(self, organisation_id: UUID) -> UUID:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        held = self._memberships.of_person(organisation_id, actor.id)
        if any(membership.status is not MemberStatus.REMOVED for membership in held):
            raise Conflict(
                "You belong to this business, so a colleague has to decide.",
                code="own_organisation",
            )
        return actor.id

    def _locked_seller(self, scope: Scope, organisation_id: UUID) -> Organisation:
        return self._require_seller(self._organisations.find_locked(scope, organisation_id))

    def _require_seller(self, found: Organisation | None) -> Organisation:
        if found is None or found.kind is not OrganisationKind.SELLER:
            raise NotFound("Seller not found.")
        return found
