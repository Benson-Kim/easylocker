from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.access_grants.domain.grant import GrantPurpose, GrantStatus
from app.features.access_grants.tables import LIVE_STATUSES, AccessGrantRow
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.tenancy import within


@dataclass(frozen=True)
class GrantStanding:
    """What staff see of a grant. Never the code, and never who guessed."""

    id: UUID
    parcel_id: UUID
    leg_id: UUID | None
    purpose: str
    held_by: str
    status: str
    version: int
    generation: int
    wrong_tries: int
    wrong_tries_allowed: int
    expires_at: datetime
    created_at: datetime


class AccessGrantQueries:
    """The caller has checked who may read the parcel."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def of_parcel(
        self, parcel_id: UUID, request: PageRequest, now: datetime
    ) -> Page[GrantStanding]:
        page = fetch_page(
            self._session,
            within(select(AccessGrantRow), AccessGrantRow, AccessGrantRow.parcel_id == parcel_id),
            request,
            created_at=AccessGrantRow.created_at,
            row_id=AccessGrantRow.id,
        )
        return Page([_standing(row, now) for row in page.items], page.next_cursor)

    def one(self, grant_id: UUID, now: datetime) -> GrantStanding | None:
        one = AccessGrantRow.id == grant_id
        row = self._session.scalars(
            within(select(AccessGrantRow), AccessGrantRow, one).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        return _standing(row, now) if row else None


def _standing(row: AccessGrantRow, now: datetime) -> GrantStanding:
    """A code whose time is over is shown as expired, also before the worker has closed it."""
    overdue = row.status in LIVE_STATUSES and row.expires_at <= now
    return GrantStanding(
        id=row.id,
        parcel_id=row.parcel_id,
        leg_id=row.leg_id,
        purpose=row.purpose,
        held_by=row.holder_kind,
        status=GrantStatus.EXPIRED.value if overdue else row.status,
        version=row.version,
        generation=row.generation,
        wrong_tries=row.attempts,
        wrong_tries_allowed=row.attempt_limit,
        expires_at=row.expires_at,
        created_at=row.created_at,
    )


def locked_since(session: Session, parcel_id: UUID) -> datetime | None:
    """Since when the recipient has had no code that opens anything, because too many wrong ones
    were typed. None when they have one, or need none."""
    row = AccessGrantRow
    newest = (
        select(row.status, row.locked_at)
        .where(row.purpose == GrantPurpose.HANDOVER.value)
        .order_by(row.created_at.desc(), row.generation.desc())
        .limit(1)
    )
    found = session.execute(within(newest, row, row.parcel_id == parcel_id)).one_or_none()
    return found.locked_at if found and found.status == GrantStatus.LOCKED.value else None


@dataclass(frozen=True)
class GrantToTell:
    parcel_id: UUID
    purpose: GrantPurpose


def grant_to_tell(session: Session, grant_id: UUID) -> GrantToTell | None:
    row = AccessGrantRow
    statement = select(row.parcel_id, row.purpose)
    found = session.execute(within(statement, row, row.id == grant_id)).one_or_none()
    return GrantToTell(found.parcel_id, GrantPurpose(found.purpose)) if found else None


def bundle_holder(session: Session, bundle: UUID) -> UUID | None:
    """The colleague who takes these parcels over."""
    row = AccessGrantRow
    statement = select(row.holder_id).distinct()
    return session.scalars(within(statement, row, row.bundle_id == bundle)).one_or_none()


def parcel_of_code(session: Session, grant_id: UUID) -> UUID | None:
    one = AccessGrantRow.id == grant_id
    found: UUID | None = session.scalar(
        within(select(AccessGrantRow.parcel_id), AccessGrantRow, one)
    )
    return found
