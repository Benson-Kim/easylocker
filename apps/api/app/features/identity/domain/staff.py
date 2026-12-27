from collections.abc import Collection

from app.features.identity.domain.roles import RULES, OrganisationKind, Role
from app.features.identity.domain.session import Method

STAFF_ROLES = frozenset(role for role, rule in RULES.items() if rule.spans)
"""The operator's own people, whose permissions reach every organisation."""

STAFF_METHODS = frozenset({Method.PASSWORD_AND_CODE})


def makes_staff(kind: OrganisationKind, role: Role) -> bool:
    return kind is OrganisationKind.OPERATOR and role in STAFF_ROLES


def roles_in_force(roles: Collection[Role], method: Method) -> frozenset[Role]:
    """A staff role gives nothing in a session that was opened with only one proof."""
    if method in STAFF_METHODS:
        return frozenset(roles)
    return frozenset(roles) - STAFF_ROLES
