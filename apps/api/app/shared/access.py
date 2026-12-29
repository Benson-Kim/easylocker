from collections.abc import Set
from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from app.shared.scope import Scope


class Permission(str, Enum):
    """Everything a person can be allowed to do. A feature adds its own here, and identity says
    which roles hold it. Clients receive these values and build their menus from them."""

    ACCESS_GRANTS_MANAGE = "access_grants.manage"
    ACCESS_GRANTS_RESEND_OWN = "access_grants.resend_own"
    APPROVALS_DECIDE = "approvals.decide"
    AUDIT_READ = "audit.read"
    CASES_READ = "cases.read"
    CLAIMS_READ = "claims.read"
    CLAIMS_FILE = "claims.file"
    CLAIMS_PREPARE = "claims.prepare"
    CLAIMS_DECIDE = "claims.decide"
    CLAIMS_DECIDE_GRAVE = "claims.decide_grave"
    CLAIMS_PAY = "claims.pay"
    COMPLIANCE_MANAGE = "compliance.manage"
    HOLDS_DECIDE = "holds.decide"
    HOLDS_MANAGE = "holds.manage"
    COMPLIANCE_READ = "compliance.read"
    TERMS_MANAGE = "terms.manage"
    TERMS_READ = "terms.read"
    CONTRACTS_READ = "contracts.read"
    CUSTODY_EXCEPTIONS_READ = "custody_exceptions.read"
    CUSTODY_EXCEPTIONS_RESOLVE = "custody_exceptions.resolve"
    CUSTODY_TAKE = "custody.take"
    DASHBOARD_READ = "dashboard.read"
    DEVICE_EVENTS_REVIEW = "device_events.review"
    DEVICES_MANAGE = "devices.manage"
    DEVICES_PAIR = "devices.pair"
    DEVICES_READ = "devices.read"
    INVOICES_READ = "invoices.read"
    LOCATIONS_ACTIVATE = "locations.activate"
    LOCATIONS_MAINTAIN = "locations.maintain"
    LOCATIONS_MANAGE = "locations.manage"
    LOCATIONS_OPERATE = "locations.operate"
    LOCATIONS_READ = "locations.read"
    MANIFESTS_DISPATCH = "manifests.dispatch"
    MANIFESTS_READ = "manifests.read"
    MESSAGES_READ = "messages.read"
    NOTIFICATIONS_READ = "notifications.read"
    ORGANISATIONS_READ = "organisations.read"
    ORGANISATIONS_REGISTER = "organisations.register"
    ORGANISATIONS_REVIEW = "organisations.review"
    ORGANISATIONS_SUSPEND = "organisations.suspend"
    ORGANISATIONS_UPDATE = "organisations.update"
    PARCELS_BOOK = "parcels.book"
    PARCELS_CANCEL = "parcels.cancel"
    PARCELS_DISPATCH = "parcels.dispatch"
    PARCELS_READ = "parcels.read"
    PARCELS_REDIRECT = "parcels.redirect"
    PARCELS_RETURN = "parcels.return"
    PAY_ON_DELIVERY_ANSWER = "pay_on_delivery.answer"
    PAY_ON_DELIVERY_SETTLE = "pay_on_delivery.settle"
    PAYMENTS_READ = "payments.read"
    RECIPIENTS_MANAGE = "recipients.manage"
    PLATFORM_RATES_MANAGE = "platform_rates.manage"
    POINT_TERMS_MANAGE = "point_terms.manage"
    RATE_CARDS_MANAGE = "rate_cards.manage"
    RATE_CARDS_READ = "rate_cards.read"
    RECIPIENTS_READ = "recipients.read"
    REFUNDS_READ = "refunds.read"
    RIDERS_READ = "riders.read"
    SELLER_LIMITS_MANAGE = "seller_limits.manage"
    SELLER_MONEY_READ = "seller_money.read"
    SETTINGS_MANAGE = "settings.manage"
    SETTINGS_READ = "settings.read"
    STAFF_APPROVE = "staff.approve"
    STAFF_MANAGE = "staff.manage"
    STATEMENTS_READ = "statements.read"
    USERS_MANAGE = "users.manage"
    USERS_READ = "users.read"
    VEHICLES_READ = "vehicles.read"
    VISITS_DECIDE = "visits.decide"
    VISITS_READ = "visits.read"


@dataclass(frozen=True)
class Giver:
    """The role that can give someone more access. Never a person."""

    role: str
    title: str


@dataclass(frozen=True)
class Access:
    """What an actor may do: inside the organisation they act for, or in every organisation."""

    own: Set[Permission] = frozenset()
    everywhere: Set[Permission] = frozenset()
    giver: Giver | None = None

    @property
    def permissions(self) -> Set[Permission]:
        return self.own | self.everywhere

    def scope(self, permission: Permission, organisation_id: UUID | None) -> Scope | None:
        """Which records the permission reaches, or None when it is not held."""
        if permission in self.everywhere:
            return Scope.all_organisations()
        if permission in self.own and organisation_id is not None:
            return Scope.organisation(organisation_id)
        return None


NO_ACCESS = Access()
