from collections.abc import Collection, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.features.identity.domain.organisation import Decision
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.domain.staff import clash
from app.shared.access import Permission
from app.shared.errors import Conflict, Forbidden, Unauthenticated, ValidationFailed
from app.shared.request_context import Actor, ActorKind
from app.shared.scope import Scope

PERMISSION_FOR = {
    Decision.APPROVED: Permission.ORGANISATIONS_REVIEW,
    Decision.REJECTED: Permission.ORGANISATIONS_REVIEW,
    Decision.SUSPENDED: Permission.ORGANISATIONS_SUSPEND,
    Decision.REINSTATED: Permission.ORGANISATIONS_SUSPEND,
}


@dataclass(frozen=True)
class ChangeFromOutside:
    """What staff are about to change among the people of an organisation that is not theirs."""

    has_administrator: bool
    person_id: UUID
    person_is_staff: bool
    gives_a_role: bool
    reason: str | None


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

    def manages_from_outside(self, actor: Actor, kind: OrganisationKind) -> bool:
        return kind is not OrganisationKind.OPERATOR and self.manage_members(actor).everything

    def change_from_outside(self, actor: Actor, change: ChangeFromOutside) -> None:
        """Staff step in only where nobody inside is in charge, never for themselves or a
        colleague, and always with a reason."""
        if change.has_administrator:
            raise Forbidden(
                "This organisation has an administrator, who manages its people.",
                code="has_its_own_administrator",
            )
        if change.person_id == actor.id or (change.gives_a_role and change.person_is_staff):
            raise _staff_stay_outside()
        if change.reason is None:
            raise ValidationFailed("Give a reason for this change.", code="reason_required")

    def join(self, kind: OrganisationKind, *, person_is_staff: bool) -> None:
        """Staff see other organisations through their own permissions, never as a member."""
        if person_is_staff and kind is not OrganisationKind.OPERATOR:
            raise _staff_stay_outside()

    def become_staff(self, belongs_to: Sequence[str]) -> None:
        """Whoever sells, carries or hosts would decide about their own parcels and money. The
        names may be shown: only the person and administrators, who read every organisation, get
        this far."""
        if belongs_to:
            raise Conflict(
                "Platform staff cannot belong to another organisation. This person must be removed"
                f" from these first: {', '.join(belongs_to)}.",
                code="leave_other_organisations_first",
            )

    def give_for(self, actor: Actor, person_id: UUID) -> None:
        """Nobody gives themselves a role with the platform, whoever else agrees."""
        if actor.id == person_id:
            raise Forbidden(
                "You cannot give yourself a role. Ask a colleague.", code="not_for_yourself"
            )

    def keep_apart(self, held: Collection[Role], wanted: Role) -> None:
        other = clash(held, wanted)
        if other is not None:
            raise Conflict(
                f"One person cannot be both {other.value} and {wanted.value}. Take away"
                f" {other.value} first, or choose somebody else.",
                code="roles_kept_apart",
            )

    def approve_staff(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.STAFF_APPROVE)

    def review_staff(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.STAFF_MANAGE)

    def registers_for_others(self, actor: Actor) -> bool:
        """Staff register a seller without joining it. Anyone else becomes its administrator."""
        return Permission.ORGANISATIONS_REGISTER in actor.access.permissions

    def own_account(self, actor: Actor) -> None:
        if actor.kind is not ActorKind.PERSON:
            raise Unauthenticated


def _staff_stay_outside() -> Forbidden:
    return Forbidden(
        "Platform staff cannot belong to another organisation. A system administrator must take"
        " away the staff role first.",
        code="staff_stay_outside",
    )
