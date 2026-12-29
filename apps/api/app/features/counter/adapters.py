from collections.abc import Collection, Mapping
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.counter.domain import CounterReport, Shelf, plain
from app.features.counter.tables import CounterReportRow, ShelfRow, to_shelf
from app.shared.scope import Scope
from app.shared.tenancy import within

EVERYWHERE = Scope.all_organisations()


class SqlShelves:
    def __init__(self, session: Session) -> None:
        self._session = session

    def put(self, shelf: Shelf) -> None:
        values = {
            "location_id": shelf.location_id,
            "stay_id": shelf.stay_id,
            "name": shelf.name,
            "put_by": shelf.put_by,
            "put_at": shelf.put_at,
        }
        scoped = within(select(ShelfRow), ShelfRow, EVERYWHERE).get_execution_options()
        self._session.execute(
            insert(ShelfRow)
            .values(parcel_id=shelf.parcel_id, **values)
            .on_conflict_do_update(index_elements=["parcel_id"], set_=values)
            .execution_options(**scoped)
        )

    def clear(self, parcel_id: UUID) -> None:
        statement = update(ShelfRow).where(ShelfRow.parcel_id == parcel_id).values(name=None)
        self._session.execute(within(statement, ShelfRow, EVERYWHERE))

    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, Shelf]:
        statement = select(ShelfRow).where(ShelfRow.parcel_id.in_(parcel_ids))
        rows = self._session.scalars(
            within(statement, ShelfRow, EVERYWHERE).execution_options(populate_existing=True)
        )
        found = [to_shelf(row) for row in rows]
        return {shelf.parcel_id: shelf for shelf in found if shelf is not None}


class SqlReports:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, report: CounterReport) -> None:
        self._session.add(
            CounterReportRow(
                id=report.id,
                number=plain(report.number),
                exception_id=report.exception_id,
                parcel_id=report.parcel_id,
                location_id=report.location_id,
                what=report.what.value,
                words=report.words,
                said_by=report.said_by,
                created_at=report.created_at,
            )
        )
        self._session.flush()
