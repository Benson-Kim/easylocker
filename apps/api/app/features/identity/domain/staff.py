from collections.abc import Collection

from app.features.identity.domain.roles import RULES, OrganisationKind, Role
from app.features.identity.domain.session import Method
from app.shared.access import Permission

STAFF_ROLES = frozenset(role for role, rule in RULES.items() if rule.spans)
"""The operator's own people, whose permissions reach every organisation."""

APPROVERS = frozenset(
    role for role in STAFF_ROLES if Permission.STAFF_APPROVE in RULES[role].permissions
)
"""Who can be the second of two for a new colleague."""

KEPT_APART = (frozenset({Role.SYSTEM_ADMIN, Role.OPERATIONS}),)
"""Whoever hands out the roles does not also approve sellers, places and devices."""

STAFF_METHODS = frozenset({Method.PASSWORD_AND_CODE})


def makes_staff(kind: OrganisationKind, role: Role) -> bool:
    return kind is OrganisationKind.OPERATOR and role in STAFF_ROLES


def clash(held: Collection[Role], wanted: Role) -> Role | None:
    """The role that somebody has to give up before they can have this one."""
    for apart in KEPT_APART:
        if wanted in apart:
            return next((role for role in held if role in apart and role is not wanted), None)
    return None


def roles_in_force(roles: Collection[Role], method: Method) -> frozenset[Role]:
    """A staff role gives nothing in a session that was opened with only one proof."""
    if method in STAFF_METHODS:
        return frozenset(roles)
    return frozenset(roles) - STAFF_ROLES
