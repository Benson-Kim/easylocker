from collections.abc import Collection, Sequence
from dataclasses import fields
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import and_, delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.cases.domain.case import (
    Case,
    CaseKind,
    CaseRules,
    CaseStatus,
    ClosedBecause,
    Entry,
    ProvedBy,
    Trouble,
)
from app.features.cases.domain.picture import Picture
from app.features.cases.tables import NEWEST_FIRST, CaseEntryRow, CasePhotoRow, CaseRow
from app.features.settings.queries import (
    CASES_PHOTOS_KEPT_DAYS,
    CASES_READ_WITHIN_WORKING_DAYS,
    CASES_WAIT_FOR_BUYER_DAYS,
    SqlSettingValues,
)
from app.shared.scope import Scope
from app.shared.tenancy import SCOPED, within
from app.shared.versioning import update_versioned

EVERYWHERE = Scope.all_organisations()
"""Every query here names one case or one parcel, whose reader the caller has let in."""
_NAMES = tuple(item.name for item in fields(Case))
_CHANGES = tuple(name for name in _NAMES if name not in {"id", "version", "created_at"})


def _stored(case: Case, names: Sequence[str]) -> dict[str, Any]:
    def plain(value: Any) -> Any:
        if isinstance(value, Enum):
            return value.value
        return list(value) if isinstance(value, tuple) else value

    return {name: plain(getattr(case, name)) for name in names}


def to_case(row: CaseRow) -> Case:
    kept = {name: getattr(row, name) for name in _NAMES}
    return Case(
        **{
            **kept,
            "kind": CaseKind(row.kind),
            "trouble": Trouble(row.trouble) if row.trouble else None,
            "status": CaseStatus(row.status),
            "proved_by": ProvedBy(row.proved_by),
            "answered_by": tuple(row.answered_by),
            "closed_because": ClosedBecause(row.closed_because) if row.closed_because else None,
        }
    )


class SqlCases:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, case: Case) -> bool:
        added = self._session.execute(
            insert(CaseRow.__table__)  # type: ignore[arg-type]
            .values(**_stored(case, _NAMES))
            .on_conflict_do_nothing()
            .returning(CaseRow.__table__.c.id)
            .execution_options(**{SCOPED: frozenset({CaseRow.__table__})})
        )
        return added.first() is not None

    def lock(self, case_id: UUID) -> Case | None:
        return self._one(CaseRow.id == case_id)

    def lock_open(self, parcel_id: UUID) -> Case | None:
        return self._one(and_(CaseRow.parcel_id == parcel_id, CaseRow.status != "closed"))

    def lock_newest(self, parcel_id: UUID) -> Case | None:
        return self._one(CaseRow.parcel_id == parcel_id)

    def save(self, case: Case, before: int) -> None:
        update_versioned(
            self._session,
            CaseRow,
            case.id,
            reach=EVERYWHERE,
            expected_version=before,
            new_version=case.version,
            values=_stored(case, _CHANGES),
        )

    def write(self, entry: Entry) -> None:
        self._session.add(CaseEntryRow(**{**vars(entry), "kind": entry.kind.value}))
        self._session.flush()

    def silent(self, now: datetime, limit: int) -> Sequence[UUID]:
        due = within(select(CaseRow.id), CaseRow, CaseRow.waits_until <= now)
        return list(self._session.scalars(due.order_by(CaseRow.waits_until).limit(limit)))

    def _one(self, condition: Any) -> Case | None:
        row = self._session.scalars(
            within(select(CaseRow), CaseRow, condition)
            .order_by(*NEWEST_FIRST)
            .limit(1)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        return to_case(row) if row else None


class SqlPhotos:
    """In the database, so that a report and its photos are there together or not at all, and one
    that was deleted is gone everywhere but in the backups."""

    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def keep(self, photo_id: UUID, parcel_id: UUID, visit_id: UUID, picture: Picture) -> None:
        self._session.add(
            CasePhotoRow(
                id=photo_id,
                parcel_id=parcel_id,
                visit_id=visit_id,
                media_type=picture.media_type,
                width=picture.width,
                height=picture.height,
                content=picture.content,
                created_at=self._now,
                updated_at=self._now,
            )
        )
        self._session.flush()

    def attach(self, photo_ids: Collection[UUID], visit_id: UUID, entry: Entry) -> int:
        if not photo_ids:
            return 0
        row = CasePhotoRow
        free = and_(
            row.id.in_(photo_ids),
            row.visit_id == visit_id,
            row.case_id.is_(None),
            row.parcel_id.in_(
                within(select(CaseRow.parcel_id), CaseRow, CaseRow.id == entry.case_id)
            ),
        )
        changed = self._session.scalars(
            within(update(row), row, free)
            .values(case_id=entry.case_id, entry_id=entry.id, updated_at=self._now)
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        return len(changed.all())

    def forget(self, closed_before: datetime, unused_since: datetime, limit: int) -> int:
        """Of a report the row stays, so that it still says how many photos there were."""
        row = CasePhotoRow
        over = within(select(CaseRow.id), CaseRow, CaseRow.closed_at <= closed_before)
        old = self._some(and_(row.content.is_not(None), row.case_id.in_(over)), limit)
        emptied = self._session.scalars(
            within(update(row), row, row.id.in_(old))
            .values(content=None, gone_at=self._now, updated_at=self._now)
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        unused = self._some(and_(row.case_id.is_(None), row.created_at <= unused_since), limit)
        removed = self._session.scalars(
            within(delete(row), row, row.id.in_(unused))
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        return len(emptied.all()) + len(removed.all())

    def _some(self, condition: Any, limit: int) -> Any:
        ids = within(select(CasePhotoRow.id), CasePhotoRow, condition)
        return ids.limit(limit).with_for_update(skip_locked=True)


class RulesFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, moment: datetime) -> CaseRules:
        value = self._values.value
        return CaseRules(
            working_days_to_read=value(CASES_READ_WITHIN_WORKING_DAYS, moment),
            waits_for=timedelta(days=value(CASES_WAIT_FOR_BUYER_DAYS, moment)),
            photos_kept=timedelta(days=value(CASES_PHOTOS_KEPT_DAYS, moment)),
        )
