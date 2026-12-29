from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.features.settings.domain.registry import (
    APPROVALS_VALID_HOURS,
    BOOKINGS_PER_PERSON_PER_MINUTE,
    BOOKINGS_PER_SELLER_PER_MINUTE,
    BOOKINGS_PREPAY_REFUSALS_PER_DAY,
    CAPACITY_RESERVATION_HOURS,
    CLAIMS_ALARM_AFTER_DAYS,
    CLAIMS_DECIDE_WITHIN_DAYS,
    CLAIMS_LOST_AFTER_WORKING_DAYS,
    CLAIMS_MISSING_AFTER_HOURS,
    CLAIMS_PAY_WITHIN_DAYS,
    CLAIMS_SELLERS_TELL_WITHIN_DAYS,
    CLAIMS_WALL_AFTER_DAYS,
    CUSTODY_CLOCK_SKEW_MINUTES,
    CUSTODY_DECIDE_WITHIN_HOURS,
    CUSTODY_GAP_ALERT_HOURS,
    CUSTODY_PAPER_MAX_AGE_DAYS,
    CUSTODY_PENDING_WINDOW_HOURS,
    CUSTODY_POSITION_DAYS,
    CUSTODY_UNCONFIRMED_ALERT_HOURS,
    DELIVERY_ATTEMPT_LIMIT,
    DELIVERY_HOURS_BETWEEN_ATTEMPTS,
    DELIVERY_LEFT_EARLY_COUNTS,
    DELIVERY_REFUSED_GOES_BACK_MINUTES,
    DEVICES_HEAR_WITHIN_HOURS,
    GRANTS_HAND_ON_MINUTES,
    GRANTS_LOCATION_WRONG_TRIES,
    GRANTS_LOCKED_ANSWER_MINUTES,
    GRANTS_LOCKED_HOLDS_HOURS,
    GRANTS_MAX_CODES,
    GRANTS_MAX_TRIES,
    GRANTS_OFFLINE_CAP_HOURS,
    GRANTS_ONLINE_CAP_HOURS,
    GRANTS_PARCEL_WRONG_TRIES,
    GRANTS_SECOND_PERSON_ABOVE_VALUE,
    GRANTS_SOURCE_WRONG_TRIES,
    GRANTS_WRONG_TRIES_WINDOW_MINUTES,
    HOLDS_AGREE_WITHIN_HOURS,
    HOLDS_REVIEW_EVERY_HOURS,
    INVITATIONS_VALID_DAYS,
    LIABILITY_CAP_AMOUNT,
    LOCATIONS_INTERIM_ACTIVATION,
    MESSAGE_SETTINGS,
    PAPERS_CONFIRM_EVERY_DAYS,
    PAPERS_LIGHT_VEHICLE_CLASSES,
    PAPERS_MOTORCYCLE_CLASSES,
    PAPERS_MUST_LAST_DAYS,
    PAPERS_TELL_BEFORE_DAYS,
    PAPERS_THREE_WHEELER_CLASSES,
    PAY_ON_DELIVERY_COLLECT_AFTER_ANSWER_HOURS,
    PAY_ON_DELIVERY_GIVE_UP_AFTER_DAYS,
    PAY_ON_DELIVERY_MAX_CLAIMS,
    PAY_ON_DELIVERY_REMIND_SELLER_MINUTES,
    PAY_ON_DELIVERY_SETTLE_AFTER_HOURS,
    PAY_ON_DELIVERY_SUPPORT_AFTER_HOURS,
    PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES,
    PICKUP_LOCKER_WINDOW_HOURS,
    PICKUP_MINIMUM_NOTICE_HOURS,
    PICKUP_MORE_TIME_HOURS,
    PICKUP_MORE_TIME_TIMES,
    PICKUP_STAFFED_WINDOW_HOURS,
    POINTS_TERMS_NOTICE_DAYS,
    PRICING_CURRENCY,
    PRICING_QUOTE_VALID_MINUTES,
    REGISTRY,
    RIDERS_CALL_AFTER_MINUTES,
    RIDERS_CALL_WITHIN_MINUTES,
    RIDERS_EMERGENCY_NUMBER,
    RIDERS_EXPECTED_HAND_OFF_HOURS,
    SELLERS_MAX_DECLARED_VALUE,
    SELLERS_PARCELS_PER_DAY,
    SELLERS_STAFFED_FIRST_PARCELS,
    STAFF_DAY_LOOKS_AT_MOST,
    STAFF_DAY_LOOKS_TOLD_AFTER,
    STAFF_FRESH_MINUTES,
    STAFF_IDLE_MINUTES,
    STAFF_LOOKS_AT_MOST,
    STAFF_LOOKS_TOLD_AFTER,
    TERMS_NOTICE_DAYS,
    VISITS_CALLS,
    VISITS_NEAR_METRES,
    VISITS_ONE_STOP_METRES,
    VISITS_ONE_STOP_MINUTES,
    VISITS_WAIT_MINUTES,
    WATCH_AT_HUB_HOURS,
    WATCH_DISPUTED_HOURS,
    WATCH_EXPIRED_HOURS,
    WATCH_IN_CUSTODY_HOURS,
    WATCH_LATE_HOURS,
    WATCH_RETURNING_HOURS,
    SettingKey,
    known,
)
from app.features.settings.domain.request import RequestStatus
from app.features.settings.domain.scopes import EVERYWHERE, Placement, ScopeKind, SettingScope
from app.features.settings.policy import SettingsPolicy
from app.features.settings.tables import SettingRequestRow, SettingRow, stored_kind
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.standing import NamesOf

__all__ = [
    "APPROVALS_VALID_HOURS",
    "BOOKINGS_PER_PERSON_PER_MINUTE",
    "BOOKINGS_PER_SELLER_PER_MINUTE",
    "BOOKINGS_PREPAY_REFUSALS_PER_DAY",
    "CAPACITY_RESERVATION_HOURS",
    "CLAIMS_ALARM_AFTER_DAYS",
    "CLAIMS_DECIDE_WITHIN_DAYS",
    "CLAIMS_LOST_AFTER_WORKING_DAYS",
    "CLAIMS_MISSING_AFTER_HOURS",
    "CLAIMS_PAY_WITHIN_DAYS",
    "CLAIMS_SELLERS_TELL_WITHIN_DAYS",
    "CLAIMS_WALL_AFTER_DAYS",
    "CUSTODY_CLOCK_SKEW_MINUTES",
    "CUSTODY_DECIDE_WITHIN_HOURS",
    "CUSTODY_GAP_ALERT_HOURS",
    "CUSTODY_PAPER_MAX_AGE_DAYS",
    "CUSTODY_PENDING_WINDOW_HOURS",
    "CUSTODY_POSITION_DAYS",
    "CUSTODY_UNCONFIRMED_ALERT_HOURS",
    "DELIVERY_ATTEMPT_LIMIT",
    "DELIVERY_HOURS_BETWEEN_ATTEMPTS",
    "DELIVERY_LEFT_EARLY_COUNTS",
    "DELIVERY_REFUSED_GOES_BACK_MINUTES",
    "DEVICES_HEAR_WITHIN_HOURS",
    "EVERYWHERE",
    "GRANTS_HAND_ON_MINUTES",
    "GRANTS_LOCATION_WRONG_TRIES",
    "GRANTS_LOCKED_ANSWER_MINUTES",
    "GRANTS_LOCKED_HOLDS_HOURS",
    "GRANTS_MAX_CODES",
    "GRANTS_MAX_TRIES",
    "GRANTS_OFFLINE_CAP_HOURS",
    "GRANTS_ONLINE_CAP_HOURS",
    "GRANTS_PARCEL_WRONG_TRIES",
    "GRANTS_SECOND_PERSON_ABOVE_VALUE",
    "GRANTS_SOURCE_WRONG_TRIES",
    "GRANTS_WRONG_TRIES_WINDOW_MINUTES",
    "HOLDS_AGREE_WITHIN_HOURS",
    "HOLDS_REVIEW_EVERY_HOURS",
    "INVITATIONS_VALID_DAYS",
    "LIABILITY_CAP_AMOUNT",
    "LOCATIONS_INTERIM_ACTIVATION",
    "MESSAGE_SETTINGS",
    "PAPERS_CONFIRM_EVERY_DAYS",
    "PAPERS_LIGHT_VEHICLE_CLASSES",
    "PAPERS_MOTORCYCLE_CLASSES",
    "PAPERS_MUST_LAST_DAYS",
    "PAPERS_TELL_BEFORE_DAYS",
    "PAPERS_THREE_WHEELER_CLASSES",
    "PAY_ON_DELIVERY_COLLECT_AFTER_ANSWER_HOURS",
    "PAY_ON_DELIVERY_GIVE_UP_AFTER_DAYS",
    "PAY_ON_DELIVERY_MAX_CLAIMS",
    "PAY_ON_DELIVERY_REMIND_SELLER_MINUTES",
    "PAY_ON_DELIVERY_SETTLE_AFTER_HOURS",
    "PAY_ON_DELIVERY_SUPPORT_AFTER_HOURS",
    "PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES",
    "PICKUP_LOCKER_WINDOW_HOURS",
    "PICKUP_MINIMUM_NOTICE_HOURS",
    "PICKUP_MORE_TIME_HOURS",
    "PICKUP_MORE_TIME_TIMES",
    "PICKUP_STAFFED_WINDOW_HOURS",
    "POINTS_TERMS_NOTICE_DAYS",
    "PRICING_CURRENCY",
    "PRICING_QUOTE_VALID_MINUTES",
    "RIDERS_CALL_AFTER_MINUTES",
    "RIDERS_CALL_WITHIN_MINUTES",
    "RIDERS_EMERGENCY_NUMBER",
    "RIDERS_EXPECTED_HAND_OFF_HOURS",
    "SELLERS_MAX_DECLARED_VALUE",
    "SELLERS_PARCELS_PER_DAY",
    "SELLERS_STAFFED_FIRST_PARCELS",
    "STAFF_DAY_LOOKS_AT_MOST",
    "STAFF_DAY_LOOKS_TOLD_AFTER",
    "STAFF_FRESH_MINUTES",
    "STAFF_IDLE_MINUTES",
    "STAFF_LOOKS_AT_MOST",
    "STAFF_LOOKS_TOLD_AFTER",
    "TERMS_NOTICE_DAYS",
    "VISITS_CALLS",
    "VISITS_NEAR_METRES",
    "VISITS_ONE_STOP_METRES",
    "VISITS_ONE_STOP_MINUTES",
    "VISITS_WAIT_MINUTES",
    "WATCH_AT_HUB_HOURS",
    "WATCH_DISPUTED_HOURS",
    "WATCH_EXPIRED_HOURS",
    "WATCH_IN_CUSTODY_HOURS",
    "WATCH_LATE_HOURS",
    "WATCH_RETURNING_HOURS",
    "Placement",
    "ScopeKind",
    "SettingQueries",
    "SettingScope",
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
    needs_two_people: bool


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
        return _narrowest(key, found, placement)

    def values(
        self, keys: Sequence[SettingKey[Any]], at: datetime, placement: Placement = EVERYWHERE
    ) -> dict[str, Any]:
        """Several settings by name, in one query."""
        found = self._changes.in_force([key.name for key in keys], at, placement)
        return {key.name: _narrowest(key, found, placement) for key in keys}

    def revisions(self, keys: Sequence[SettingKey[Any]], scope: SettingScope) -> dict[str, int]:
        """How often each was changed in exactly this scope."""
        found = self._changes.revisions([key.name for key in keys], scope)
        return {key.name: found.get(key.name, 0) for key in keys}


def _narrowest(
    key: SettingKey[T], found: Mapping[tuple[str, SettingScope], Any], placement: Placement
) -> T:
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
                    needs_two_people=key.needs_two,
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


@dataclass(frozen=True)
class SettingRequestCard:
    id: UUID
    version: int
    name: str
    organisation_id: UUID | None
    location_id: UUID | None
    value: Any
    setting_version: int
    effective_from: datetime | None
    reason: str = field(repr=False)
    status: str
    requested_by: UUID
    requested_by_name: str | None
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_by_name: str | None
    decided_at: datetime | None


class SettingRequestQueries:
    def __init__(self, session: Session, policy: SettingsPolicy, names_of: NamesOf) -> None:
        self._session = session
        self._names_of = names_of
        self._policy = policy

    def one(self, actor: Actor, request_id: UUID, now: datetime) -> SettingRequestCard:
        self._policy.read(actor)
        statement = select(SettingRequestRow).where(SettingRequestRow.id == request_id)
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Request not found.")
        return self._cards([row], now)[0]

    def page(
        self, actor: Actor, status: RequestStatus | None, request: PageRequest, now: datetime
    ) -> Page[SettingRequestCard]:
        """Newest first. Filtered by the status as it is stored."""
        self._policy.read(actor)
        statement = select(SettingRequestRow)
        if status is not None:
            statement = statement.where(SettingRequestRow.status == status.value)
        found = fetch_page(
            self._session,
            statement,
            request,
            created_at=SettingRequestRow.created_at,
            row_id=SettingRequestRow.id,
        )
        return Page(self._cards(found.items, now), found.next_cursor)

    def _cards(self, rows: Sequence[SettingRequestRow], now: datetime) -> list[SettingRequestCard]:
        people = {row.requested_by for row in rows} | {row.decided_by for row in rows}
        names = self._names_of(self._session, [one for one in people if one is not None])
        return [_request_card(row, now, names) for row in rows]


def _request_card(
    row: SettingRequestRow, now: datetime, names: Mapping[UUID, str]
) -> SettingRequestCard:
    """One that nobody decided in time is shown as lapsed, also before it is asked for again."""
    overdue = row.status == RequestStatus.OPEN.value and row.expires_at <= now
    kind = row.scope_kind
    return SettingRequestCard(
        id=row.id,
        version=row.version,
        name=row.name,
        organisation_id=row.scope_id if kind == ScopeKind.ORGANISATION.value else None,
        location_id=row.scope_id if kind == ScopeKind.LOCATION.value else None,
        value=row.value,
        setting_version=row.setting_revision,
        effective_from=row.effective_from,
        reason=row.reason,
        status=RequestStatus.LAPSED.value if overdue else row.status,
        requested_by=row.requested_by,
        requested_by_name=names.get(row.requested_by),
        created_at=row.created_at,
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_by_name=names.get(row.decided_by) if row.decided_by else None,
        decided_at=row.decided_at,
    )
