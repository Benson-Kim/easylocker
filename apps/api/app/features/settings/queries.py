from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.features.settings.domain.registry import (
    CAPACITY_RESERVATION_HOURS,
    CUSTODY_CLOCK_SKEW_MINUTES,
    GRANTS_LOCATION_WRONG_TRIES,
    GRANTS_MAX_CODES,
    GRANTS_MAX_TRIES,
    GRANTS_OFFLINE_CAP_HOURS,
    GRANTS_ONLINE_CAP_HOURS,
    GRANTS_PARCEL_WRONG_TRIES,
    GRANTS_SOURCE_WRONG_TRIES,
    GRANTS_WRONG_TRIES_WINDOW_MINUTES,
    PRICING_CURRENCY,
    PRICING_QUOTE_VALID_MINUTES,
    REGISTRY,
    SettingKey,
    known,
)
from app.features.settings.domain.scopes import EVERYWHERE, Placement, ScopeKind, SettingScope
from app.features.settings.policy import SettingsPolicy
from app.features.settings.tables import SettingRow, stored_kind
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor

__all__ = [
    "CAPACITY_RESERVATION_HOURS",
    "CUSTODY_CLOCK_SKEW_MINUTES",
    "EVERYWHERE",
    "GRANTS_LOCATION_WRONG_TRIES",
    "GRANTS_MAX_CODES",
    "GRANTS_MAX_TRIES",
    "GRANTS_OFFLINE_CAP_HOURS",
    "GRANTS_ONLINE_CAP_HOURS",
    "GRANTS_PARCEL_WRONG_TRIES",
    "GRANTS_SOURCE_WRONG_TRIES",
    "GRANTS_WRONG_TRIES_WINDOW_MINUTES",
    "PRICING_CURRENCY",
    "PRICING_QUOTE_VALID_MINUTES",
    "Placement",
    "SettingQueries",
    "SqlSettingValues",
]

T = TypeVar("T")
PLATFORM_ID = UUID(int=0)


@dataclass(frozen=True)
class CurrentSetting:
    """version counts the changes made in the narrowest scope asked about. source says which scope
    the value comes from: a value can be inherited."""

    name: str
    description: str
    kind: str
    minimum: int | None
    maximum: int | None
    default: Any
    allowed_scopes: list[str]
    in_use: bool
    value: Any
    source: str
    version: int


class _Changes:
    def __init__(self, session: Session) -> None:
        self._session = session

    def in_force(
        self, names: Sequence[str], at: datetime, placement: Placement
    ) -> dict[tuple[str, SettingScope], Any]:
        """The newest value of each setting in each scope, in one query."""
        kind = func.coalesce(SettingRow.scope_kind, ScopeKind.PLATFORM.value)
        owner = func.coalesce(SettingRow.scope_id, PLATFORM_ID)
        rows = self._session.execute(
            select(SettingRow.name, kind, SettingRow.scope_id, SettingRow.value)
            .distinct(SettingRow.name, kind, owner)
            .where(
                SettingRow.name.in_(names),
                SettingRow.effective_from <= at,
                tuple_(kind, owner).in_(_pairs(placement)),
            )
            .order_by(
                SettingRow.name,
                kind,
                owner,
                SettingRow.effective_from.desc(),
                SettingRow.revision.desc(),
            )
        )
        return {
            (name, SettingScope(ScopeKind(found), scope_id)): value
            for name, found, scope_id, value in rows
        }

    def revisions(self, names: Sequence[str], scope: SettingScope) -> dict[str, int]:
        rows = self._session.execute(
            select(SettingRow.name, func.max(SettingRow.revision))
            .where(
                SettingRow.name.in_(names),
                SettingRow.scope_kind.is_not_distinct_from(stored_kind(scope)),
                SettingRow.scope_id.is_not_distinct_from(scope.id),
            )
            .group_by(SettingRow.name)
        )
        return {name: revision for name, revision in rows}


def _pairs(placement: Placement) -> list[tuple[str, UUID]]:
    return [(scope.kind.value, scope.id or PLATFORM_ID) for scope in placement.narrowest_first()]


class SqlSettingValues:
    def __init__(self, session: Session) -> None:
        self._changes = _Changes(session)

    def value(self, key: SettingKey[T], at: datetime, placement: Placement = EVERYWHERE) -> T:
        found = self._changes.in_force([key.name], at, placement)
        for scope in placement.narrowest_first():
            if (key.name, scope) in found:
                return key.parse(found[key.name, scope])
        return key.parse(key.default)


class SettingQueries:
    def __init__(self, session: Session, policy: SettingsPolicy) -> None:
        self._session = session
        self._changes = _Changes(session)
        self._policy = policy

    def current(
        self, actor: Actor, at: datetime, placement: Placement, names: Sequence[str] | None = None
    ) -> list[CurrentSetting]:
        self._policy.read(actor)
        keys = [known(name) for name in names] if names else list(REGISTRY.values())
        wanted = [key.name for key in keys]
        scopes = placement.narrowest_first()
        found = self._changes.in_force(wanted, at, placement)
        revisions = self._changes.revisions(wanted, scopes[0])
        settings = []
        for key in keys:
            source = next((scope for scope in scopes if (key.name, scope) in found), None)
            settings.append(
                CurrentSetting(
                    name=key.name,
                    description=key.description,
                    kind=key.rule.kind,
                    minimum=key.rule.minimum,
                    maximum=key.rule.maximum,
                    default=key.default,
                    allowed_scopes=[kind.value for kind in ScopeKind if kind in key.scopes],
                    in_use=key.in_use,
                    value=found[key.name, source] if source else key.default,
                    source=source.kind.value if source else "default",
                    version=revisions.get(key.name, 0),
                )
            )
        return settings

    def one(self, actor: Actor, name: str, at: datetime, placement: Placement) -> CurrentSetting:
        return self.current(actor, at, placement, [name])[0]

    def history(
        self, actor: Actor, name: str, scope: SettingScope, request: PageRequest
    ) -> Page[SettingRow]:
        self._policy.read(actor)
        statement = select(SettingRow).where(
            SettingRow.name == known(name).name,
            SettingRow.scope_kind.is_not_distinct_from(stored_kind(scope)),
            SettingRow.scope_id.is_not_distinct_from(scope.id),
        )
        return fetch_page(
            self._session,
            statement,
            request,
            created_at=SettingRow.created_at,
            row_id=SettingRow.id,
        )
