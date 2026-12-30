from collections.abc import Mapping
from types import MappingProxyType

from app.features.approvals.domain import ApprovalKind
from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor

NEEDED: Mapping[ApprovalKind, Permission] = MappingProxyType(
    {
        ApprovalKind.EXTRA_CODE: Permission.ACCESS_GRANTS_MANAGE,
        ApprovalKind.TAKE_CUSTODY: Permission.CUSTODY_TAKE,
        ApprovalKind.ACCEPT_HAND_OVER: Permission.CUSTODY_EXCEPTIONS_RESOLVE,
        ApprovalKind.CORRECT_HOLDER: Permission.CUSTODY_EXCEPTIONS_RESOLVE,
        ApprovalKind.CHANGE_RECIPIENT_PHONE: Permission.RECIPIENT_PHONES_CHANGE,
    }
)
"""Whoever asks for a step or approves it may also take that step."""


class ApprovalPolicy:
    """Only the platform's own staff approve, each only what they may do themselves."""

    def needed(self, kind: ApprovalKind) -> tuple[Permission, ...]:
        """What both people hold when they agree, and still hold when the step is taken."""
        return Permission.APPROVALS_DECIDE, NEEDED[kind]

    def decide(self, actor: Actor, kind: ApprovalKind) -> None:
        for permission in self.needed(kind):
            if not actor.scope_for(permission).everything:
                raise Forbidden

    def kinds(self, actor: Actor) -> list[ApprovalKind]:
        """What this person may see and decide."""
        actor.scope_for(Permission.APPROVALS_DECIDE)
        return [kind for kind in ApprovalKind if NEEDED[kind] in actor.access.everywhere]
