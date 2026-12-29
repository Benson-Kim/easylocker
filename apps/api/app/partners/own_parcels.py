"""Whether somebody has a part in the parcel they decide about, by what they are to it outside of
their work: its recipient, or one of its seller's people."""

from collections.abc import Callable, Collection, Mapping
from types import MappingProxyType
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.queries import parcel_of_code
from app.features.custody.queries import parcel_of_correction, parcel_of_exception
from app.features.identity.queries import sellers_and_numbers_of
from app.features.number_changes.queries import parcel_of_change
from app.features.parcels.queries import is_from_or_for
from app.shared.ports import Subject

ParcelOf = Callable[[Session, UUID], UUID | None]


def _itself(session: Session, parcel_id: UUID) -> UUID | None:
    return parcel_id


PARCEL_OF: Mapping[str, ParcelOf] = MappingProxyType(
    {
        "parcel": _itself,
        "access_grant": parcel_of_code,
        "custody_exception": parcel_of_exception,
        "custody_correction": parcel_of_correction,
        "recipient_phone_change": parcel_of_change,
    }
)


def is_own_parcel(session: Session, subject: Subject, people: Collection[UUID]) -> bool:
    parcel_id = PARCEL_OF[subject.kind](session, subject.id)
    if parcel_id is None:
        return False
    sellers, numbers = sellers_and_numbers_of(session, people)
    return is_from_or_for(session, parcel_id, sellers, numbers)
