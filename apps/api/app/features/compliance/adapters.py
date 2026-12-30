from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.features.compliance.domain.kinds import (
    CheckedHow,
    LicenceClass,
    PaperKind,
    SubjectKind,
    VehicleKind,
)
from app.features.compliance.domain.paper import Paper, PaperFacts, PaperStatus, Vehicle
from app.features.compliance.tables import PaperRow
from app.shared.access import Permission
from app.shared.standing import StillHold
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


class SqlPapers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, paper: Paper) -> None:
        facts = paper.facts
        self._session.add(
            PaperRow(
                id=paper.id,
                subject_kind=paper.subject_kind.value,
                subject_id=paper.subject_id,
                kind=facts.kind.value,
                number=facts.number,
                number_key=paper.number_key,
                issuer=facts.issuer,
                holder_name=facts.holder_name,
                valid_from=facts.valid_from,
                valid_to=facts.valid_to,
                file_reference=facts.file_reference,
                licence_classes=[one.value for one in facts.licence_classes],
                vehicle_kind=facts.vehicle.kind.value if facts.vehicle else None,
                vehicle_registration=facts.vehicle.registration if facts.vehicle else None,
                covers_delivery=facts.covers_delivery,
                status=paper.status.value,
                owner_id=paper.owner_id,
                added_by=paper.added_by,
                version=paper.version,
                created_at=paper.created_at,
                updated_at=paper.updated_at,
            )
        )
        self._session.flush()

    def find_locked(self, paper_id: UUID) -> Paper | None:
        statement = within(select(PaperRow), PaperRow, PaperRow.id == paper_id).with_for_update()
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return _to_paper(row) if row else None

    def number_is_free(self, kind: PaperKind, number_key: str, subject_id: UUID) -> bool:
        name = f"compliance_paper:{kind.value}:{number_key}"
        self._session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(name, 0))))
        taken = and_(
            PaperRow.kind == kind.value,
            PaperRow.number_key == number_key,
            PaperRow.status == PaperStatus.CHECKED.value,
            PaperRow.subject_id != subject_id,
        )
        found = within(select(PaperRow.id), PaperRow, taken).limit(1)
        return self._session.scalar(found) is None

    def save(self, paper: Paper, expected_version: int) -> None:
        update_versioned(
            self._session,
            PaperRow,
            paper.id,
            reach=PaperRow.id == paper.id,
            expected_version=expected_version,
            new_version=paper.version,
            values={
                "status": paper.status.value,
                "owner_id": paper.owner_id,
                "checked_by": paper.checked_by,
                "checked_at": paper.checked_at,
                "checked_how": paper.checked_how.value if paper.checked_how else None,
                "last_confirmed_at": paper.last_confirmed_at,
                "ended_by": paper.ended_by,
                "ended_at": paper.ended_at,
                "end_reason": paper.end_reason,
                "updated_at": paper.updated_at,
            },
        )


def _to_paper(row: PaperRow) -> Paper:
    vehicle = (
        Vehicle(VehicleKind(row.vehicle_kind), row.vehicle_registration)
        if row.vehicle_kind and row.vehicle_registration
        else None
    )
    return Paper(
        id=row.id,
        subject_kind=SubjectKind(row.subject_kind),
        subject_id=row.subject_id,
        facts=PaperFacts(
            kind=PaperKind(row.kind),
            number=row.number,
            issuer=row.issuer,
            holder_name=row.holder_name,
            valid_from=row.valid_from,
            valid_to=row.valid_to,
            file_reference=row.file_reference,
            licence_classes=tuple(LicenceClass(one) for one in row.licence_classes),
            vehicle=vehicle,
            covers_delivery=row.covers_delivery,
        ),
        status=PaperStatus(row.status),
        owner_id=row.owner_id,
        added_by=row.added_by,
        checked_by=row.checked_by,
        checked_at=row.checked_at,
        checked_how=CheckedHow(row.checked_how) if row.checked_how else None,
        last_confirmed_at=row.last_confirmed_at,
        ended_by=row.ended_by,
        ended_at=row.ended_at,
        end_reason=row.end_reason,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class KeepersNow:
    def __init__(self, session: Session, still_hold: StillHold) -> None:
        self._session = session
        self._still_hold = still_hold

    def keeps_papers(self, person_id: UUID) -> bool:
        return self._still_hold(self._session, [person_id], Permission.COMPLIANCE_MANAGE)
