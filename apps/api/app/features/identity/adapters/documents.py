from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.document import (
    Document,
    DocumentKind,
    ReviewStatus,
    StoredObject,
)
from app.features.identity.ports import RecordedDecision
from app.features.identity.tables import DocumentRow, OrganisationDecisionRow
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


def _review_values(document: Document) -> dict[str, Any]:
    return {
        "review_status": document.review_status.value,
        "reviewed_by": document.reviewed_by,
        "updated_at": document.updated_at,
    }


class SqlDocuments:
    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, document: Document) -> None:
        self._database.add(
            DocumentRow(
                id=document.id,
                organisation_id=document.organisation_id,
                kind=document.kind.value,
                object_key=document.content.key,
                content_sha256=document.content.content_sha256,
                mime=document.content.mime,
                size_bytes=document.content.size_bytes,
                expires_on=document.expires_on,
                version=document.version,
                created_at=document.created_at,
                **_review_values(document),
            )
        )
        self._database.flush()

    def find_locked(self, organisation_id: UUID, document_id: UUID) -> Document | None:
        statement = within(
            select(DocumentRow).where(DocumentRow.id == document_id),
            DocumentRow,
            Scope.organisation(organisation_id),
        )
        locked = statement.with_for_update().execution_options(populate_existing=True)
        row = self._database.scalars(locked).one_or_none()
        if row is None:
            return None
        return Document(
            id=row.id,
            organisation_id=row.organisation_id,
            kind=DocumentKind(row.kind),
            content=StoredObject(row.object_key, row.content_sha256, row.mime, row.size_bytes),
            review_status=ReviewStatus(row.review_status),
            reviewed_by=row.reviewed_by,
            expires_on=row.expires_on,
            version=row.version,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def save(self, document: Document, expected_version: int) -> None:
        update_versioned(
            self._database,
            DocumentRow,
            document.id,
            expected_version=expected_version,
            new_version=document.version,
            values=_review_values(document),
            reach=Scope.organisation(document.organisation_id),
        )


class SqlDecisionLog:
    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, decision: RecordedDecision) -> None:
        self._database.add(
            OrganisationDecisionRow(
                id=decision.id,
                organisation_id=decision.organisation_id,
                organisation_version=decision.organisation_version,
                decision=decision.decision.value,
                reason=decision.reason,
                decided_by=decision.decided_by,
                created_at=decision.created_at,
            )
        )
        self._database.flush()
