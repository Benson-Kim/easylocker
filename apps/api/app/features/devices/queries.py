from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.features.devices.domain import Device, DeviceKind, DeviceStatus, Purpose, request_message
from app.features.devices.policy import DevicePolicy
from app.features.devices.tables import DeviceRow, to_device, to_key
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within

__all__ = [
    "DeviceFilter",
    "DeviceQueries",
    "DeviceSignatures",
    "KnownDevices",
    "has_a_phone_in_use",
    "last_heard_of",
    "place_last_heard_of",
]

EVERYWHERE = Scope.all_organisations()


@dataclass(frozen=True)
class DeviceFilter:
    kind: DeviceKind | None = None
    status: DeviceStatus | None = None
    flagged: bool = False
    silent_since: datetime | None = None


class DeviceQueries:
    def __init__(self, session: Session, policy: DevicePolicy) -> None:
        self._session = session
        self._policy = policy

    def one(self, actor: Actor, device_id: UUID) -> DeviceRow:
        statement = select(DeviceRow).where(DeviceRow.id == device_id)
        found = within(statement, DeviceRow, self._policy.read(actor))
        row: DeviceRow | None = self._session.scalars(
            found.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Device not found.")
        return row

    def page(self, actor: Actor, wanted: DeviceFilter, request: PageRequest) -> Page[DeviceRow]:
        statement = within(select(DeviceRow), DeviceRow, self._policy.read(actor))
        if wanted.kind:
            statement = statement.where(DeviceRow.kind == wanted.kind.value)
        if wanted.status:
            statement = statement.where(DeviceRow.status == wanted.status.value)
        if wanted.flagged:
            statement = statement.where(DeviceRow.flagged_at.is_not(None))
        if wanted.silent_since:
            statement = statement.where(
                DeviceRow.status == DeviceStatus.ACTIVE.value,
                or_(
                    DeviceRow.last_contact_at < wanted.silent_since,
                    DeviceRow.last_contact_at.is_(None),
                ),
            )
        return fetch_page(
            self._session,
            statement,
            request,
            created_at=DeviceRow.created_at,
            row_id=DeviceRow.id,
        )


class DeviceSignatures:
    """Proves who sent a request. There is no session: whoever holds the key is the device."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def sender(
        self, device_id: UUID, purpose: Purpose, body: bytes, signature: str
    ) -> Actor | None:
        """None for an unknown device and for a bad signature alike. A revoked device is still
        recognised, because what it signed before must reach the server."""
        statement = select(DeviceRow).where(DeviceRow.id == device_id)
        row = self._session.scalars(within(statement, DeviceRow, EVERYWHERE)).one_or_none()
        if row is None or not to_key(row).verifies(request_message(purpose, body), signature):
            return None
        return Actor.device(row.id, row.organisation_id)


def has_a_phone_in_use(session: Session, user_id: UUID) -> bool:
    theirs = DeviceRow.user_id == user_id
    in_use = DeviceRow.status == DeviceStatus.ACTIVE.value
    statement = select(DeviceRow.id).where(theirs, in_use).limit(1)
    return session.scalar(within(statement, DeviceRow, theirs)) is not None


def last_heard_of(session: Session, user_id: UUID) -> datetime | None:
    """The last sign of any phone of this person, also of one that is on hold."""
    statement = select(func.max(DeviceRow.last_contact_at)).where(DeviceRow.user_id == user_id)
    found: datetime | None = session.scalar(within(statement, DeviceRow, EVERYWHERE))
    return found


def place_last_heard_of(session: Session, location_id: UUID) -> datetime | None:
    """The last sign of any phone that works at this place now. None when it has none, or when
    none of them has reported yet."""
    row = DeviceRow
    statement = select(func.max(row.last_contact_at)).where(
        row.location_id == location_id, row.status == DeviceStatus.ACTIVE.value
    )
    found: datetime | None = session.scalar(within(statement, row, EVERYWHERE))
    return found


class KnownDevices:
    """For features that work on what devices sent. It is not scoped: never answer a person with
    it."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find(self, device_ids: Collection[UUID]) -> Mapping[UUID, Device]:
        statement = select(DeviceRow).where(DeviceRow.id.in_(device_ids))
        rows = self._session.scalars(
            within(statement, DeviceRow, EVERYWHERE).execution_options(populate_existing=True)
        )
        return {row.id: to_device(row) for row in rows}

    def took_the_place_of(self, device_id: UUID, earlier_id: UUID) -> bool:
        """Also over several phones, each of which replaced the one before. It counts from the
        moment that a second person agreed to it."""
        at, seen = device_id, {device_id}
        while (before := self._replaced_by(at)) is not None and before not in seen:
            if before == earlier_id:
                return True
            seen.add(before)
            at = before
        return False

    def _replaced_by(self, device_id: UUID) -> UUID | None:
        row = DeviceRow
        statement = select(row.replaces_device_id).where(
            row.id == device_id, row.approved_by.is_not(None)
        )
        found: UUID | None = self._session.scalar(within(statement, row, EVERYWHERE))
        return found

    def with_unjudged_events(self, after: UUID | None, limit: int) -> list[UUID]:
        return self._ids(DeviceRow.judged_through < DeviceRow.acknowledged_through, after, limit)

    def waiting_behind_a_gap(self, after: UUID | None, limit: int) -> list[UUID]:
        return self._ids(DeviceRow.acknowledged_through < DeviceRow.last_sequence, after, limit)

    def _ids(self, condition: ColumnElement[bool], after: UUID | None, limit: int) -> list[UUID]:
        """In the order of their ids, so that a device that stays on the list hides no other."""
        statement = select(DeviceRow.id).where(condition).order_by(DeviceRow.id).limit(limit)
        if after is not None:
            statement = statement.where(DeviceRow.id > after)
        return list(self._session.scalars(within(statement, DeviceRow, EVERYWHERE)))
