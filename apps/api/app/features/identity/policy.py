from app.features.identity.domain.organisation import Decision
from app.features.identity.domain.roles import OrganisationKind
from app.shared.access import Permission
from app.shared.errors import Unauthenticated
from app.shared.request_context import Actor, ActorKind
from app.shared.scope import Scope

PERMISSION_FOR = {
    Decision.APPROVED: Permission.ORGANISATIONS_REVIEW,
    Decision.REJECTED: Permission.ORGANISATIONS_REVIEW,
    Decision.SUSPENDED: Permission.ORGANISATIONS_SUSPEND,
    Decision.REINSTATED: Permission.ORGANISATIONS_SUSPEND,
}


class IdentityPolicy:
    """Who may do what to organisations and their people. Records outside the returned scope are
    reported as missing, never as forbidden."""

    def read_organisation(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.ORGANISATIONS_READ)

    def update_organisation(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.ORGANISATIONS_UPDATE)

    def review_sellers(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.ORGANISATIONS_REVIEW)

    def decide_on_sellers(self, actor: Actor, decision: Decision) -> Scope:
        return actor.scope_for(PERMISSION_FOR[decision])

    def read_members(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.USERS_READ)

    def manage_members(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.USERS_MANAGE)

    def manage_members_of(self, actor: Actor, kind: OrganisationKind) -> None:
        """The operator's own people hold power over every organisation, so managing them takes
        a permission of its own."""
        if kind is OrganisationKind.OPERATOR:
            actor.scope_for(Permission.STAFF_MANAGE)

    def registers_for_others(self, actor: Actor) -> bool:
        """Staff register a seller without joining it. Anyone else becomes its administrator."""
        return Permission.ORGANISATIONS_REGISTER in actor.access.permissions

    def own_account(self, actor: Actor) -> None:
        if actor.kind is not ActorKind.PERSON:
            raise Unauthenticated
