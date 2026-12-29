from dataclasses import dataclass, field
from uuid import UUID

from app.features.approvals.domain import Approval, ApprovalKind
from app.features.approvals.policy import ApprovalPolicy
from app.features.approvals.ports import Approvals, Standing, ValidFor
from app.shared.errors import Conflict, Forbidden, NotFound
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import ActorKind, RequestContext
from app.shared.uninvolved import Uninvolved

__all__ = ["ApprovalCommands", "ApprovalDecision", "ApprovalKind", "ApprovalsInUse", "AskApproval"]


@dataclass(frozen=True)
class AskApproval:
    kind: ApprovalKind
    subject_id: UUID
    reason: str = field(repr=False)


@dataclass(frozen=True)
class ApprovalDecision:
    approval_id: UUID
    version: int


def _record(audit: AuditTrail, action: str, approval: Approval) -> None:
    subject = Subject("approval", approval.id)
    audit.record(AuditRecord(action, subject, approval.snapshot(), version=approval.version))


class ApprovalCommands:
    """One person asks and a different one approves, each signed in as themselves."""

    def __init__(
        self,
        context: RequestContext,
        approvals: Approvals,
        valid_for: ValidFor,
        audit: AuditTrail,
        policy: ApprovalPolicy,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._approvals = approvals
        self._valid_for = valid_for
        self._audit = audit
        self._policy = policy
        self._uninvolved = uninvolved

    def permit_ask(self, kind: ApprovalKind) -> None:
        self._policy.decide(self._context.actor, kind)

    def permit_decide(self, approval_id: UUID) -> None:
        self._find(approval_id)

    def ask(self, command: AskApproval) -> Approval:
        self.permit_ask(command.kind)
        now = self._context.now()
        self._uninvolved.require(command.kind.about(command.subject_id), self._person())
        self._replace_lapsed(command)
        approval = Approval.ask(
            command.kind,
            command.subject_id,
            command.reason,
            self._person(),
            self._valid_for.at(now),
            now,
        )
        self._approvals.add(approval)
        _record(self._audit, "approval.requested", approval)
        return approval

    def approve(self, command: ApprovalDecision) -> Approval:
        approval = self._at_version(command)
        self._uninvolved.require(approval.kind.about(approval.subject_id), self._person())
        approval.approve(self._person(), self._context.now())
        return self._saved(approval, command.version, "approval.approved")

    def decline(self, command: ApprovalDecision) -> Approval:
        approval = self._at_version(command)
        approval.decline(self._person(), self._context.now())
        return self._saved(approval, command.version, "approval.declined")

    def _replace_lapsed(self, command: AskApproval) -> None:
        earlier = self._approvals.open_for(command.kind, command.subject_id)
        if earlier is None:
            return
        if not earlier.has_expired(self._context.now()):
            raise Conflict(
                "Someone already asked for this. Approve or decline that request.",
                code="approval_already_requested",
            )
        before = earlier.version
        earlier.lapse(self._context.now())
        self._saved(earlier, before, "approval.lapsed")

    def _at_version(self, command: ApprovalDecision) -> Approval:
        approval = self._find(command.approval_id)
        approval.require_version(command.version)
        return approval

    def _find(self, approval_id: UUID) -> Approval:
        kinds = self._policy.kinds(self._context.actor)
        approval = self._approvals.find(kinds, approval_id)
        if approval is None:
            raise NotFound("Approval not found.")
        return approval

    def _saved(self, approval: Approval, before: int, action: str) -> Approval:
        self._approvals.save(approval, before)
        _record(self._audit, action, approval)
        return approval

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.kind is not ActorKind.PERSON or actor.id is None:
            raise Forbidden("Only a person can approve something.")
        return actor.id


class ApprovalsInUse:
    """For the feature that takes the step, in its own transaction. If the step fails, the
    approval is not spent either. It counts for nothing once one of the two has left or may not
    decide about this kind any more."""

    def __init__(
        self,
        context: RequestContext,
        approvals: Approvals,
        standing: Standing,
        audit: AuditTrail,
        policy: ApprovalPolicy,
    ) -> None:
        self._context = context
        self._approvals = approvals
        self._standing = standing
        self._audit = audit
        self._policy = policy

    def use(self, approval_id: UUID, kind: ApprovalKind, subject_id: UUID) -> tuple[UUID, UUID]:
        """Returns the two people. Raises Conflict with code approval_needed or approval_expired."""
        approval = self._approvals.find([kind], approval_id)
        if approval is None:
            raise Conflict("Two people have not approved this.", code="approval_needed")
        return self._spend(approval, kind, subject_id)

    def use_given_by(
        self, people: frozenset[UUID], kind: ApprovalKind, subject_id: UUID
    ) -> tuple[UUID, UUID]:
        """For whoever knows the people and not the approval. It is spent only when these two gave
        it. Raises the same as use."""
        now = self._context.now()
        for approval in self._approvals.given_for(kind, subject_id):
            if frozenset(approval.people or ()) == people and not approval.has_expired(now):
                return self._spend(approval, kind, subject_id)
        raise Conflict("Two people have not approved this.", code="approval_needed")

    def _spend(self, approval: Approval, kind: ApprovalKind, subject_id: UUID) -> tuple[UUID, UUID]:
        before = approval.version
        people = approval.use(kind, subject_id, self._context.now())
        if not all(
            self._standing.still_may(people, permission) for permission in self._policy.needed(kind)
        ):
            raise Conflict(
                "One of the two who agreed may not decide about this any more. Ask again.",
                code="approval_needed",
            )
        self._approvals.save(approval, before)
        _record(self._audit, "approval.used", approval)
        return people
