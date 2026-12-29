from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.tables import StaffNoticeRow, took_part
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


class SqlStaffNotices:
    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, notice: StaffNotice) -> None:
        self._database.add(
            StaffNoticeRow(
                id=notice.id,
                kind=notice.kind.value,
                person_id=notice.person_id,
                request_id=notice.request_id,
                version=notice.version,
                created_at=notice.created_at,
                updated_at=notice.updated_at,
            )
        )
        self._database.flush()

    def find_locked(self, notice_id: UUID) -> StaffNotice | None:
        statement = within(
            select(StaffNoticeRow), StaffNoticeRow, StaffNoticeRow.id == notice_id
        ).with_for_update()
        row = self._database.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        return StaffNotice(
            id=row.id,
            kind=StaffNoticeKind(row.kind),
            person_id=row.person_id,
            request_id=row.request_id,
            seen_by=row.seen_by,
            seen_at=row.seen_at,
            version=row.version,
            created_at=row.created_at,
            updated_at=row.updated_at,
            took_part=took_part(self._database, [row.request_id])[row.request_id],
        )

    def was_told(self, kind: StaffNoticeKind, person_id: UUID, since: datetime) -> bool:
        told = and_(
            StaffNoticeRow.person_id == person_id,
            StaffNoticeRow.kind == kind.value,
            StaffNoticeRow.created_at > since,
        )
        statement = within(select(StaffNoticeRow.id), StaffNoticeRow, told).limit(1)
        return self._database.scalar(statement) is not None

    def save(self, notice: StaffNotice, expected_version: int) -> None:
        update_versioned(
            self._database,
            StaffNoticeRow,
            notice.id,
            reach=StaffNoticeRow.id == notice.id,
            expected_version=expected_version,
            new_version=notice.version,
            values={
                "seen_by": notice.seen_by,
                "seen_at": notice.seen_at,
                "updated_at": notice.updated_at,
            },
        )
