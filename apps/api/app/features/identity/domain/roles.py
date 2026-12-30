from collections.abc import Collection, Iterable
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

from app.shared.access import Access, Giver, Permission


class OrganisationKind(str, Enum):
    OPERATOR = "operator"
    SELLER = "seller"
    CARRIER = "carrier"
    POINT_HOST = "point_host"
    SITE_HOST = "site_host"


class Role(str, Enum):
    """In order of precedence: the first role a person holds is the one history records."""

    SYSTEM_ADMIN = "system_admin"
    OPERATIONS = "operations"
    SUPPORT = "support"
    FINANCE = "finance"
    MAINTENANCE = "maintenance"
    SELLER_ADMIN = "seller_admin"
    SELLER_STAFF = "seller_staff"
    CARRIER_DISPATCHER = "carrier_dispatcher"
    RIDER = "rider"
    POINT_STAFF = "point_staff"


@dataclass(frozen=True)
class RoleRule:
    """placements are the kinds of organisation the role can be held in. The database repeats
    them in role_placement. A role that spans organisations uses its permissions in all of them."""

    placements: frozenset[OrganisationKind]
    permissions: frozenset[Permission]
    spans: bool = False


def _staff(*permissions: Permission) -> RoleRule:
    return RoleRule(frozenset({OrganisationKind.OPERATOR}), frozenset(permissions), spans=True)


def _member(placements: Iterable[OrganisationKind], *permissions: Permission) -> RoleRule:
    return RoleRule(frozenset(placements), frozenset(permissions))


RULES = MappingProxyType(
    {
        Role.SYSTEM_ADMIN: _staff(
            Permission.AUDIT_READ,
            Permission.COMPLIANCE_READ,
            Permission.LOCATIONS_MANAGE,
            Permission.LOCATIONS_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.ORGANISATIONS_REGISTER,
            Permission.ORGANISATIONS_UPDATE,
            Permission.PLATFORM_RATES_MANAGE,
            Permission.POINT_TERMS_MANAGE,
            Permission.RATE_CARDS_MANAGE,
            Permission.RATE_CARDS_READ,
            Permission.SETTINGS_MANAGE,
            Permission.SETTINGS_READ,
            Permission.STAFF_APPROVE,
            Permission.STAFF_MANAGE,
            Permission.USERS_MANAGE,
            Permission.USERS_READ,
        ),
        Role.OPERATIONS: _staff(
            Permission.CLAIMS_DECIDE_GRAVE,
            Permission.CLAIMS_READ,
            Permission.ACCESS_GRANTS_MANAGE,
            Permission.APPROVALS_DECIDE,
            Permission.COMPLIANCE_MANAGE,
            Permission.COMPLIANCE_READ,
            Permission.CUSTODY_EXCEPTIONS_READ,
            Permission.CUSTODY_TAKE,
            Permission.DASHBOARD_READ,
            Permission.DEVICES_MANAGE,
            Permission.DEVICES_PAIR,
            Permission.DEVICES_READ,
            Permission.LOCATIONS_ACTIVATE,
            Permission.LOCATIONS_MANAGE,
            Permission.HOLDS_DECIDE,
            Permission.HOLDS_MANAGE,
            Permission.TERMS_MANAGE,
            Permission.TERMS_READ,
            Permission.LOCATIONS_OPERATE,
            Permission.LOCATIONS_READ,
            Permission.MANIFESTS_READ,
            Permission.MESSAGES_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.ORGANISATIONS_REGISTER,
            Permission.ORGANISATIONS_REVIEW,
            Permission.ORGANISATIONS_SUSPEND,
            Permission.ORGANISATIONS_UPDATE,
            Permission.PARCELS_DISPATCH,
            Permission.PARCELS_READ,
            Permission.PARCELS_RETURN,
            Permission.PLATFORM_RATES_MANAGE,
            Permission.POINT_TERMS_MANAGE,
            Permission.RATE_CARDS_MANAGE,
            Permission.RATE_CARDS_READ,
            Permission.RIDERS_READ,
            Permission.SELLER_LIMITS_MANAGE,
            Permission.SETTINGS_MANAGE,
            Permission.SETTINGS_READ,
            Permission.STAFF_APPROVE,
            Permission.USERS_MANAGE,
            Permission.USERS_READ,
            Permission.VISITS_READ,
        ),
        Role.SUPPORT: _staff(
            Permission.CLAIMS_PREPARE,
            Permission.ACCESS_GRANTS_MANAGE,
            Permission.APPROVALS_DECIDE,
            Permission.CASES_READ,
            Permission.CLAIMS_READ,
            Permission.CUSTODY_EXCEPTIONS_READ,
            Permission.CUSTODY_EXCEPTIONS_RESOLVE,
            Permission.DEVICES_MANAGE,
            Permission.DEVICES_READ,
            Permission.DEVICE_EVENTS_REVIEW,
            Permission.HOLDS_MANAGE,
            Permission.TERMS_READ,
            Permission.MESSAGES_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.PARCELS_READ,
            Permission.PARCELS_REDIRECT,
            Permission.PARCELS_RETURN,
            Permission.PAY_ON_DELIVERY_SETTLE,
            Permission.USERS_READ,
            Permission.VISITS_DECIDE,
            Permission.VISITS_READ,
        ),
        Role.FINANCE: _staff(
            Permission.CLAIMS_DECIDE,
            Permission.CLAIMS_DECIDE_GRAVE,
            Permission.CLAIMS_PAY,
            Permission.CLAIMS_READ,
            Permission.CONTRACTS_READ,
            Permission.INVOICES_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.PAYMENTS_READ,
            Permission.REFUNDS_READ,
            Permission.STATEMENTS_READ,
            Permission.VISITS_READ,
        ),
        Role.MAINTENANCE: _staff(
            Permission.LOCATIONS_MAINTAIN,
            Permission.LOCATIONS_READ,
            Permission.NOTIFICATIONS_READ,
        ),
        Role.SELLER_ADMIN: _member(
            {OrganisationKind.SELLER},
            Permission.CLAIMS_FILE,
            Permission.ACCESS_GRANTS_RESEND_OWN,
            Permission.DEVICES_MANAGE,
            Permission.DEVICES_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.ORGANISATIONS_UPDATE,
            Permission.PARCELS_BOOK,
            Permission.PARCELS_CANCEL,
            Permission.PARCELS_READ,
            Permission.PARCELS_RETURN,
            Permission.PAY_ON_DELIVERY_ANSWER,
            Permission.RECIPIENTS_MANAGE,
            Permission.RECIPIENTS_READ,
            Permission.SELLER_MONEY_READ,
            Permission.USERS_MANAGE,
            Permission.USERS_READ,
            Permission.VISITS_READ,
        ),
        Role.SELLER_STAFF: _member(
            {OrganisationKind.SELLER},
            Permission.CLAIMS_FILE,
            Permission.ACCESS_GRANTS_RESEND_OWN,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.PARCELS_BOOK,
            Permission.PARCELS_CANCEL,
            Permission.PARCELS_READ,
            Permission.PARCELS_RETURN,
            Permission.PAY_ON_DELIVERY_ANSWER,
            Permission.RECIPIENTS_MANAGE,
            Permission.RECIPIENTS_READ,
            Permission.VISITS_READ,
        ),
        Role.CARRIER_DISPATCHER: _member(
            {OrganisationKind.CARRIER},
            Permission.DEVICES_MANAGE,
            Permission.DEVICES_READ,
            Permission.MANIFESTS_DISPATCH,
            Permission.MANIFESTS_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.ORGANISATIONS_READ,
            Permission.RATE_CARDS_READ,
            Permission.RIDERS_READ,
            Permission.VEHICLES_READ,
            Permission.VISITS_READ,
        ),
        Role.RIDER: _member(
            {OrganisationKind.SELLER, OrganisationKind.CARRIER, OrganisationKind.OPERATOR},
            Permission.DEVICES_PAIR,
            Permission.NOTIFICATIONS_READ,
            Permission.VISITS_READ,
        ),
        Role.POINT_STAFF: _member(
            {OrganisationKind.POINT_HOST},
            Permission.DEVICES_PAIR,
            Permission.LOCATIONS_OPERATE,
            Permission.LOCATIONS_READ,
            Permission.NOTIFICATIONS_READ,
        ),
    }
)

ADMINISTRATORS = MappingProxyType(
    {
        OrganisationKind.OPERATOR: Role.SYSTEM_ADMIN,
        OrganisationKind.SELLER: Role.SELLER_ADMIN,
    }
)
"""The role that manages an organisation's own people. The operator manages the others."""

_GIVERS = MappingProxyType(
    {
        Role.SYSTEM_ADMIN: Giver(Role.SYSTEM_ADMIN.value, "A system administrator"),
        Role.SELLER_ADMIN: Giver(
            Role.SELLER_ADMIN.value, "A seller administrator of your organisation"
        ),
        Role.OPERATIONS: Giver(Role.OPERATIONS.value, "The operations team"),
    }
)


def fits(role: Role, kind: OrganisationKind) -> bool:
    return kind in RULES[role].placements


def in_order(roles: Collection[Role]) -> list[Role]:
    return [role for role in Role if role in roles]


def access_of(roles: Collection[Role], kind: OrganisationKind) -> Access:
    """What these roles add up to, in an organisation of this kind."""
    own: set[Permission] = set()
    everywhere: set[Permission] = set()
    for role in roles:
        rule = RULES[role]
        (everywhere if rule.spans else own).update(rule.permissions)
    giver = _GIVERS[ADMINISTRATORS.get(kind, Role.OPERATIONS)]
    return Access(frozenset(own), frozenset(everywhere), giver)
