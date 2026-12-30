"""What each seller may do, kept as settings that can differ by seller."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.parcels.domain.facts import VisitRules
from app.features.parcels.ports import NewLimits, SellerRules
from app.features.settings.commands import ChangeSetting, SettingCommands
from app.features.settings.queries import (
    BOOKINGS_PER_PERSON_PER_MINUTE,
    BOOKINGS_PER_SELLER_PER_MINUTE,
    BOOKINGS_PREPAY_REFUSALS_PER_DAY,
    DELIVERY_ATTEMPT_LIMIT,
    DELIVERY_HOURS_BETWEEN_ATTEMPTS,
    DELIVERY_LEFT_EARLY_COUNTS,
    PAYMENT_SELLERS_PAY_FIRST,
    SELLERS_MAX_DECLARED_VALUE,
    SELLERS_PARCELS_PER_DAY,
    SELLERS_STAFFED_FIRST_PARCELS,
    Placement,
    ScopeKind,
    SettingScope,
    SqlSettingValues,
)
from app.shared.errors import StaleVersion

LIMITS = (SELLERS_PARCELS_PER_DAY, SELLERS_MAX_DECLARED_VALUE)
KEYS = (
    BOOKINGS_PER_PERSON_PER_MINUTE,
    BOOKINGS_PER_SELLER_PER_MINUTE,
    BOOKINGS_PREPAY_REFUSALS_PER_DAY,
    SELLERS_STAFFED_FIRST_PARCELS,
    PAYMENT_SELLERS_PAY_FIRST,
    *LIMITS,
)


def _scope(seller_id: UUID) -> SettingScope:
    return SettingScope(ScopeKind.ORGANISATION, seller_id)


class RulesFromSettings:
    def __init__(self, session: Session, now: datetime) -> None:
        self._values = SqlSettingValues(session)
        self._now = now

    def of(self, seller_id: UUID | None) -> SellerRules:
        found = self._values.values(KEYS, self._now, Placement(seller_id))
        return SellerRules(
            bookings_per_person_per_minute=found[BOOKINGS_PER_PERSON_PER_MINUTE.name],
            bookings_per_seller_per_minute=found[BOOKINGS_PER_SELLER_PER_MINUTE.name],
            prepay_refusals_per_day=found[BOOKINGS_PREPAY_REFUSALS_PER_DAY.name],
            parcels_per_day=found[SELLERS_PARCELS_PER_DAY.name],
            max_declared_value=found[SELLERS_MAX_DECLARED_VALUE.name],
            staffed_first_parcels=found[SELLERS_STAFFED_FIRST_PARCELS.name],
            pays_first=found[PAYMENT_SELLERS_PAY_FIRST.name],
        )

    def limits_version(self, seller_id: UUID) -> int:
        return sum(self._values.revisions(LIMITS, _scope(seller_id)).values())


class LimitsAsSettings:
    """Only a limit that differs is changed, and the setting says whether one person may. Their
    version is how often either was changed, so a change made through the settings counts too."""

    def __init__(self, values: SqlSettingValues, commands: SettingCommands, now: datetime) -> None:
        self._values = values
        self._now = now
        self._commands = commands

    def change(self, seller_id: UUID, version: int, limits: NewLimits, reason: str) -> int:
        scope = _scope(seller_id)
        revisions = self._values.revisions(LIMITS, scope)
        if sum(revisions.values()) != version:
            raise StaleVersion
        now_allowed = self._values.values(LIMITS, self._now, Placement(seller_id))
        if limits.parcels_per_day != now_allowed[SELLERS_PARCELS_PER_DAY.name]:
            self._change(SELLERS_PARCELS_PER_DAY.name, scope, limits.parcels_per_day, reason)
            version += 1
        if limits.max_declared_value != now_allowed[SELLERS_MAX_DECLARED_VALUE.name]:
            self._change(
                SELLERS_MAX_DECLARED_VALUE.name, scope, f"{limits.max_declared_value:.2f}", reason
            )
            version += 1
        return version

    def _change(self, name: str, scope: SettingScope, value: int | str, reason: str) -> None:
        revision = self._values.revisions(LIMITS, scope)[name]
        self._commands.change(ChangeSetting(name, scope, value, revision, reason=reason))


class VisitsFromSettings:
    def __init__(self, session: Session, now: datetime) -> None:
        self._values = SqlSettingValues(session)
        self._now = now

    def visits(self) -> VisitRules:
        return VisitRules(
            self._values.value(DELIVERY_ATTEMPT_LIMIT, self._now),
            timedelta(hours=self._values.value(DELIVERY_HOURS_BETWEEN_ATTEMPTS, self._now)),
            self._values.value(DELIVERY_LEFT_EARLY_COUNTS, self._now),
        )
