from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, select, true
from sqlalchemy.orm import Session

from app.features.cases.domain.case import (
    OURS,
    CaseKind,
    CaseStatus,
    EntryKind,
    is_for_the_seller,
)
from app.features.cases.policy import CasePolicy
from app.features.cases.tables import NEWEST_FIRST, CaseEntryRow, CasePhotoRow, CaseRow
from app.features.parcels.queries import parcel_labels, phones_corrected_at
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf, nobody_named
from app.shared.tenancy import within


@dataclass(frozen=True)
class PhotoCard:
    id: UUID
    width: int
    height: int
    gone_at: datetime | None


@dataclass(frozen=True)
class EntryCard:
    kind: str
    is_ours: bool
    body: str = field(repr=False)
    author_name: str | None
    created_at: datetime
    photos: Sequence[PhotoCard]


@dataclass(frozen=True)
class CaseCard:
    case: CaseRow
    entries: Sequence[EntryCard]
    reader_has_changed: bool = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self.case, name)


@dataclass(frozen=True)
class KnownCase:
    """Enough to say that there is one."""

    id: UUID
    reference: str
    status: str
    visit_id: UUID
    created_at: datetime
    due_at: datetime | None
    closed_at: datetime | None
    is_for_the_seller: bool


@dataclass(frozen=True)
class ShownPhoto:
    media_type: str
    content: bytes = field(repr=False)


@dataclass(frozen=True)
class CaseFilter:
    status: CaseStatus | None = None
    kind: CaseKind | None = None
    parcel_id: UUID | None = None
    reference: str | None = None


def _theirs(session: Session, parcel_id: UUID) -> Any:
    """Only what the person said who has the number now."""
    corrected_at = phones_corrected_at(session, [parcel_id]).get(parcel_id)
    is_theirs = CaseRow.created_at >= corrected_at if corrected_at else true()
    return and_(CaseRow.parcel_id == parcel_id, is_theirs)


def _newest(session: Session, condition: Any) -> CaseRow | None:
    statement = within(select(CaseRow), CaseRow, condition)
    return session.scalars(statement.order_by(*NEWEST_FIRST).limit(1)).one_or_none()


class CaseQueries:
    def __init__(self, session: Session, names_of: NamesOf = nobody_named) -> None:
        self._session = session
        self._names_of = names_of
        self._policy = CasePolicy()

    def newest(self, parcel_id: UUID) -> KnownCase | None:
        row = _newest(self._session, _theirs(self._session, parcel_id))
        if row is None:
            return None
        return KnownCase(
            row.id,
            row.reference,
            row.status,
            row.visit_id,
            row.created_at,
            row.due_at,
            row.closed_at,
            is_for_the_seller(row.kind, row.trouble),
        )

    def of_buyer(self, parcel_id: UUID) -> CaseCard:
        row = _newest(self._session, _theirs(self._session, parcel_id))
        if row is None:
            raise NotFound("There is no report about this parcel.", code="no_report")
        return CaseCard(row, self._entries(row.id))

    def page(self, actor: Actor, wanted: CaseFilter, request: PageRequest) -> Page[CaseRow]:
        self._policy.read(actor)
        row = CaseRow
        statement = within(select(row), row, Scope.all_organisations())
        for column, value in (
            (row.status, wanted.status.value if wanted.status else None),
            (row.kind, wanted.kind.value if wanted.kind else None),
            (row.parcel_id, wanted.parcel_id),
            (row.reference, wanted.reference),
        ):
            if value is not None:
                statement = statement.where(column == value)
        return fetch_page(
            self._session,
            statement,
            request,
            created_at=row.created_at,
            row_id=row.id,
            oldest_first=True,
        )

    def for_support(self, actor: Actor, case_id: UUID) -> CaseCard:
        self._policy.read(actor)
        row = _newest(self._session, CaseRow.id == case_id)
        if row is None:
            raise NotFound("Case not found.")
        changed = phones_corrected_at(self._session, [row.parcel_id]).get(row.parcel_id)
        has_changed = changed is not None and row.created_at < changed
        return CaseCard(row, self._entries(row.id), has_changed)

    def for_seller(self, actor: Actor, parcel_id: UUID) -> CaseCard:
        """What the buyer wrote and photographed only when they agreed. Without that, nothing at
        all of what is not for the seller to answer. Our own words to the buyer stay theirs."""
        scope = self._policy.of_own_parcels(actor)
        if parcel_id not in parcel_labels(self._session, scope, [parcel_id]):
            raise NotFound("Parcel not found.")
        row = _newest(self._session, _theirs(self._session, parcel_id))
        if row is None or not (row.seller_may_see or is_for_the_seller(row.kind, row.trouble)):
            raise NotFound("The buyer reported nothing to you.", code="no_report")
        entries = self._entries(row.id) if row.seller_may_see else ()
        return CaseCard(row, [entry for entry in entries if not entry.is_ours])

    def photo_for_seller(self, actor: Actor, parcel_id: UUID, photo_id: UUID) -> ShownPhoto:
        found = self.for_seller(actor, parcel_id)
        if not found.case.seller_may_see:
            raise NotFound("Photo not found.")
        return self.photo(found.case.id, photo_id)

    def photo(self, case_id: UUID, photo_id: UUID) -> ShownPhoto:
        row = CasePhotoRow
        wanted = and_(row.id == photo_id, row.case_id == case_id)
        found = self._session.execute(
            within(select(row.media_type, row.content), row, wanted)
        ).one_or_none()
        if found is None:
            raise NotFound("Photo not found.")
        if found.content is None:
            raise NotFound("This photo was deleted, as we promise.", code="photo_gone")
        return ShownPhoto(found.media_type, found.content)

    def _entries(self, case_id: UUID) -> list[EntryCard]:
        row, photo = CaseEntryRow, CasePhotoRow
        wrote = list(
            self._session.scalars(
                within(select(row), row, row.case_id == case_id).order_by(row.number)
            )
        )
        photos: dict[UUID, list[PhotoCard]] = {}
        shown = select(photo.entry_id, photo.id, photo.width, photo.height, photo.gone_at)
        for entry_id, *card in self._session.execute(
            within(shown, photo, photo.case_id == case_id).order_by(photo.created_at, photo.id)
        ):
            photos.setdefault(entry_id, []).append(PhotoCard(*card))
        people = {one.author_user_id for one in wrote if one.author_user_id}
        names = self._names_of(self._session, people) if people else {}
        return [
            EntryCard(
                kind=one.kind,
                is_ours=EntryKind(one.kind) in OURS,
                body=one.body,
                author_name=names.get(one.author_user_id) if one.author_user_id else None,
                created_at=one.created_at,
                photos=photos.get(one.id, []),
            )
            for one in wrote
        ]


def still_waits_with(session: Session, case_id: UUID, status: CaseStatus) -> bool:
    """Whether a case is where a message about it left it."""
    return _newest(session, and_(CaseRow.id == case_id, CaseRow.status == status.value)) is not None
