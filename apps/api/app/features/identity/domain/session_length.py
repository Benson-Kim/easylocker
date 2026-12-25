from collections.abc import Collection, Mapping
from datetime import timedelta
from types import MappingProxyType

from app.features.identity.domain.roles import Role
from app.features.identity.domain.staff import STAFF_ROLES

STAFF = timedelta(hours=12)
SELLERS = timedelta(days=7)
FIELD = timedelta(days=30)
"""Riders and point staff work for days without network."""

_LENGTHS: Mapping[Role, timedelta] = MappingProxyType(
    {
        **dict.fromkeys(STAFF_ROLES, STAFF),
        Role.SELLER_ADMIN: SELLERS,
        Role.SELLER_STAFF: SELLERS,
        Role.CARRIER_DISPATCHER: SELLERS,
        Role.RIDER: FIELD,
        Role.POINT_STAFF: FIELD,
    }
)


def length_for(roles: Collection[Role]) -> timedelta:
    """How long someone with these roles stays signed in. The shortest one counts, because the
    session gives them all. Someone without a role yet may be about to register as a seller."""
    return min((_LENGTHS[role] for role in roles), default=SELLERS)
