from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, and_, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.holds.domain.hold import (
    IN_FORCE,
    OPEN,
    AskedWayOut,
    Authority,
    Grounds,
    Hold,
    HoldScope,
    HoldStatus,
    HoldStep,
    PaperShown,
    WayOut,
    already_on_hold,
)
from app.features.holds.tables import HoldNoteRow, HoldRow
from app.features.settings.queries import (
    APPROVALS_VALID_HOURS,
    HOLDS_AGREE_WITHIN_HOURS,
    HOLDS_REVIEW_EVERY_HOURS,
    STAFF_FRESH_MINUTES,
    SqlSettingValues,
)
from app.shared.access import Permission
from app.shared.standing import StillHold
from app.shared.tenancy import within
from app.shared.versioning import update_versioned

STOPS = [status.value for status in IN_FORCE]


class SqlHolds:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, hold: Hold) -> None:
        row = HoldRow(
            id=hold.id,
            scope=hold.scope.value,
            subject_id=hold.subject_id,
            grounds=hold.grounds.value,
            placed_by=hold.placed_by,
            version=hold.version,
            created_at=hold.created_at,
            **_changing_columns(hold),
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise already_on_hold() from None

    def open_about(self, scope: HoldScope, subject_id: UUID | None) -> Hold | None:
        same = and_(
            HoldRow.scope == scope.value,
            HoldRow.subject_id.is_not_distinct_from(subject_id),
            HoldRow.status.in_([status.value for status in OPEN]),
        )
        return self._one(same)

    def find_locked(self, hold_id: UUID) -> Hold | None:
        return self._one(HoldRow.id == hold_id)

    def save(self, hold: Hold, expected_version: int) -> None:
        values = _changing_columns(hold)
        if hold.status is HoldStatus.LIFTED:
            values["settled_through"] = None
        update_versioned(
            self._session,
            HoldRow,
            hold.id,
            reach=HoldRow.id == hold.id,
            expected_version=expected_version,
            new_version=hold.version,
            values=values,
        )

    def note(self, hold: Hold, step: HoldStep, by: UUID, text: str, now: datetime) -> None:
        self._session.add(
            HoldNoteRow(
                id=uuid4(),
                hold_id=hold.id,
                hold_version=hold.version,
                step=step.value,
                by=by,
                text=text,
                created_at=now,
            )
        )
        self._session.flush()

    def _one(self, wanted: ColumnElement[bool]) -> Hold | None:
        statement = within(select(HoldRow), HoldRow, wanted).with_for_update()
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return _to_hold(row) if row else None


class HoldProgress:
    """How far the news of a hold has come through what it covers."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def take(self, hold_id: UUID) -> HoldRow | None:
        """Locked. None when there is nothing left to do for it."""
        to_do = and_(
            HoldRow.id == hold_id,
            HoldRow.settled_at.is_(None),
            or_(HoldRow.status.in_(STOPS), HoldRow.status == HoldStatus.LIFTED.value),
        )
        statement = within(select(HoldRow), HoldRow, to_do).with_for_update()
        row: HoldRow | None = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return row

    def came_to(self, hold_id: UUID, parcel_id: UUID) -> None:
        self._update(hold_id, settled_through=parcel_id)

    def settle(self, hold_id: UUID, now: datetime) -> None:
        self._update(hold_id, settled_at=now)

    def overdue(self, now: datetime) -> Sequence[UUID]:
        """Each once for each time it is due."""
        row = HoldRow
        due = and_(
            row.status.in_(STOPS),
            row.due_at <= now,
            row.chased_for.is_distinct_from(row.due_at),
        )
        statement = (
            within(update(row), row, due)
            .values(chased_for=row.due_at)
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        return self._session.scalars(statement).all()

    def _update(self, hold_id: UUID, **values: Any) -> None:
        self._session.execute(
            within(update(HoldRow), HoldRow, HoldRow.id == hold_id)
            .values(**values)
            .execution_options(synchronize_session=False)
        )


class RulesFromSettings:
    def __init__(self, session: Session, still_holds: Callable[[UUID, Permission], bool]) -> None:
        self._values = SqlSettingValues(session)
        self._still_holds = still_holds

    def agree_within(self, now: datetime) -> timedelta:
        return timedelta(hours=self._values.value(HOLDS_AGREE_WITHIN_HOURS, now))

    def request_valid_for(self, now: datetime) -> timedelta:
        return timedelta(hours=self._values.value(APPROVALS_VALID_HOURS, now))

    def review_every(self, now: datetime) -> timedelta:
        return timedelta(hours=self._values.value(HOLDS_REVIEW_EVERY_HOURS, now))

    def fresh_for(self, now: datetime) -> timedelta:
        return timedelta(minutes=self._values.value(STAFF_FRESH_MINUTES, now))

    def still_manages(self, person_id: UUID) -> bool:
        return self._still_holds(person_id, Permission.HOLDS_MANAGE)


def standing_rules(session: Session, still_hold: StillHold) -> RulesFromSettings:
    return RulesFromSettings(
        session, lambda person_id, permission: still_hold(session, [person_id], permission)
    )


def _changing_columns(hold: Hold) -> dict[str, Any]:
    asked = hold.way_out
    taker = asked.authority if asked else None
    return {
        "status": hold.status.value,
        "in_force_since": hold.in_force_since,
        "agreed_by": hold.agreed_by,
        "due_at": hold.due_at,
        "way_out": asked.way.value if asked else None,
        "way_out_asked_by": asked.asked_by if asked else None,
        "way_out_asked_at": asked.asked_at if asked else None,
        "may_tell": asked.may_tell if asked else None,
        "officer_name": taker.officer_name if taker else None,
        "officer_number": taker.officer_number if taker else None,
        "station": taker.station if taker else None,
        "paper": taker.paper.value if taker else None,
        "paper_number": taker.paper_number if taker else None,
        "confirmed_by": taker.confirmed_by if taker else None,
        "goods_list_reference": taker.goods_list_reference if taker else None,
        "taken_against_our_will": taker.taken_against_our_will if taker else None,
        "ended_by": hold.ended_by,
        "ended_at": hold.ended_at,
        "told_by": hold.told_by,
        "updated_at": hold.updated_at,
    }


def _to_hold(row: HoldRow) -> Hold:
    return Hold(
        id=row.id,
        scope=HoldScope(row.scope),
        subject_id=row.subject_id,
        grounds=Grounds(row.grounds),
        status=HoldStatus(row.status),
        placed_by=row.placed_by,
        in_force_since=row.in_force_since,
        agreed_by=row.agreed_by,
        due_at=row.due_at,
        way_out=_to_way_out(row),
        ended_by=row.ended_by,
        ended_at=row.ended_at,
        told_by=row.told_by,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _to_way_out(row: HoldRow) -> AskedWayOut | None:
    if row.way_out is None or row.way_out_asked_by is None or row.way_out_asked_at is None:
        return None
    return AskedWayOut(
        WayOut(row.way_out),
        row.way_out_asked_by,
        row.way_out_asked_at,
        _to_authority(row),
        bool(row.may_tell),
    )


def _to_authority(row: HoldRow) -> Authority | None:
    if row.paper is None:
        return None
    return Authority(
        officer_name=row.officer_name or "",
        officer_number=row.officer_number or "",
        station=row.station or "",
        paper=PaperShown(row.paper),
        paper_number=row.paper_number,
        confirmed_by=row.confirmed_by,
        goods_list_reference=row.goods_list_reference or "",
        taken_against_our_will=bool(row.taken_against_our_will),
    )
