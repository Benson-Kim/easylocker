from collections.abc import Collection

from app.features.identity.domain.roles import RULES, Role
from app.features.identity.domain.session import Method

STAFF_ROLES = frozenset(role for role, rule in RULES.items() if rule.spans)
"""The operator's own people, whose permissions reach every organisation."""

STAFF_METHODS = frozenset({Method.PASSWORD_AND_CODE})


def roles_in_force(roles: Collection[Role], method: Method) -> frozenset[Role]:
    """A staff role gives nothing in a session that was opened with only one proof."""
    if method in STAFF_METHODS:
        return frozenset(roles)
    return frozenset(roles) - STAFF_ROLES
