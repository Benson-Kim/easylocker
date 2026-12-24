from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from app.features.identity.domain.document import Document, DocumentKind
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import Documents, DocumentStore, Organisations
from app.shared.errors import NotFound, ValidationFailed
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class AttachDocument:
    organisation_id: UUID
    kind: DocumentKind
    object_key: str = field(repr=False)
    expires_on: date | None = None


class DocumentCommands:
    """Records a file that is already in the store. No route reaches this until uploads exist."""

    def __init__(
        self,
        context: RequestContext,
        organisations: Organisations,
        documents: Documents,
        store: DocumentStore,
        audit: AuditTrail,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._organisations = organisations
        self._documents = documents
        self._store = store
        self._audit = audit
        self._policy = policy

    def attach(self, command: AttachDocument) -> Document:
        scope = self._policy.update_organisation(self._context.actor)
        if self._organisations.find(scope, command.organisation_id) is None:
            raise NotFound("Organisation not found.")
        content = None
        if command.object_key.startswith(f"{command.organisation_id}/"):
            content = self._store.describe(command.object_key)
        if content is None:
            raise ValidationFailed("This file was not received.", code="file_not_found")
        document = Document.attach(
            uuid4(),
            command.organisation_id,
            command.kind,
            content,
            command.expires_on,
            self._context.now(),
        )
        self._documents.add(document)
        self._audit.record(
            AuditRecord(
                "document.attached",
                Subject("document", document.id),
                document.snapshot(),
                version=document.version,
            )
        )
        return document
