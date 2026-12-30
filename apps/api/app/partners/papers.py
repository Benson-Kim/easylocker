from uuid import UUID

from sqlalchemy.orm import Session

from app.features.compliance.wiring import PaperPartners, Subject, SubjectKind
from app.features.identity.queries import (
    carrier_name,
    organisation_names,
    person_card,
    rides_for,
)
from app.features.locations.queries import host_of


class SubjectsOfPapers:
    """A place goes by the business that runs it, because a permit is in that name."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find(self, kind: SubjectKind, subject_id: UUID) -> Subject | None:
        name = {
            SubjectKind.LOCATION: self._place,
            SubjectKind.ORGANISATION: self._carrier,
            SubjectKind.RIDER: self._rider,
        }[kind](subject_id)
        return Subject(kind, subject_id, name) if name else None

    def _place(self, location_id: UUID) -> str | None:
        host = host_of(self._session, location_id)
        return organisation_names(self._session, [host]).get(host) if host else None

    def _carrier(self, organisation_id: UUID) -> str | None:
        return carrier_name(self._session, organisation_id)

    def _rider(self, person_id: UUID) -> str | None:
        if not rides_for(self._session, person_id):
            return None
        card = person_card(self._session, person_id)
        return card.name if card else None


PAPER_PARTNERS = PaperPartners(subjects=SubjectsOfPapers)
