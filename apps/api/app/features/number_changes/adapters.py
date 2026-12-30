from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.number_changes.domain.change import (
    OPEN,
    Because,
    ChangeStatus,
    NumberChange,
    Side,
)
from app.features.number_changes.tables import NumberChangeRow
from app.shared.errors import Conflict
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.versioning import update_versioned

EVERYWHERE = Scope.all_organisations()
SAME_NAME = (
    "parcel_id",
    "from_phone",
    "to_phone",
    "evidence",
    "written_by",
    "by_seller",
    "seller_agreed_by",
    "seller_agreed_at",
    "first_person",
    "second_person",
    "started_at",
    "takes_effect_at",
    "objected_at",
    "decided_by",
    "decided_at",
    "note",
    "ended_at",
    "alone",
    "late_at",
    "created_at",
    "updated_at",
)


class SqlNumberChanges:
    """The commands decide who may reach a change, by the parcel it is about."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, change: NumberChange) -> None:
        row = NumberChangeRow(
            id=change.id,
            version=change.version,
            organisation_id=change.seller_id,
            **_values(change),
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise Conflict(
                "Another number for this parcel waits already.", code="change_open"
            ) from None

    def find(self, change_id: UUID) -> NumberChange | None:
        return self._one(NumberChangeRow.id == change_id, held=False)

    def lock(self, change_id: UUID) -> NumberChange | None:
        return self._one(NumberChangeRow.id == change_id, held=True)

    def lock_open(self, parcel_id: UUID) -> NumberChange | None:
        is_open = NumberChangeRow.status.in_([status.value for status in OPEN])
        return self._one(and_(NumberChangeRow.parcel_id == parcel_id, is_open), held=True)

    def corrected_alone_since(self, parcel_id: UUID, moment: datetime) -> list[NumberChange]:
        row = NumberChangeRow
        statement = within(select(row), row, EVERYWHERE).where(
            row.parcel_id == parcel_id,
            row.alone,
            row.status == ChangeStatus.DONE.value,
            row.started_at.is_(None),
            row.created_at >= moment,
        )
        held = statement.order_by(row.created_at, row.id).with_for_update()
        return [_change(one) for one in self._session.scalars(held)]

    def save(self, change: NumberChange, expected_version: int) -> None:
        update_versioned(
            self._session,
            NumberChangeRow,
            change.id,
            reach=EVERYWHERE,
            expected_version=expected_version,
            new_version=change.version,
            values=_values(change),
        )

    def _one(self, wanted: ColumnElement[bool], *, held: bool) -> NumberChange | None:
        statement = within(select(NumberChangeRow), NumberChangeRow, EVERYWHERE).where(wanted)
        if held:
            statement = statement.with_for_update()
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return _change(row) if row else None


def _values(change: NumberChange) -> dict[str, Any]:
    return {
        **{name: getattr(change, name) for name in SAME_NAME},
        "because": change.because.value,
        "status": change.status.value,
        "objected_by": change.objected_by.value if change.objected_by else None,
    }


def _change(row: NumberChangeRow) -> NumberChange:
    return NumberChange(
        id=row.id,
        version=row.version,
        seller_id=row.organisation_id,
        because=Because(row.because),
        status=ChangeStatus(row.status),
        objected_by=Side(row.objected_by) if row.objected_by else None,
        **{name: getattr(row, name) for name in SAME_NAME},
    )
