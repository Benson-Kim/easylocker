from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, model_validator

from app.features.parcels.commands.recipients import EditRecipient, PhoneEntry, SaveRecipient
from app.features.parcels.router.addresses import AddressItem
from app.features.parcels.router.fields import Email, Name, Phone, SearchText, Version
from app.features.parcels.wiring import recipient_queries, saved_recipients
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, replays
from app.shared.ports import Subject

router = APIRouter(prefix="/recipients", tags=["recipients"])


class PhoneRequest(RequestModel):
    """The same number typed twice."""

    number: Phone
    confirmation: Phone

    def entry(self) -> PhoneEntry:
        return PhoneEntry(self.number, self.confirmation)


class NewRecipient(RequestModel):
    name: Name
    phone: PhoneRequest
    email: Email | None = None
    address_id: UUID | None = None


class RecipientChanges(RequestModel):
    """A field left out keeps its value. Null clears email and address_id."""

    version: Version
    name: Name | None = None
    phone: PhoneRequest | None = None
    email: Email | None = None
    address_id: UUID | None = None

    @model_validator(mode="after")
    def require_real_changes(self) -> "RecipientChanges":
        changed = self.model_fields_set - {"version"}
        if not changed:
            raise ValueError("send at least one field to change")
        if any(getattr(self, name) is None for name in changed & {"name", "phone"}):
            raise ValueError("name and phone cannot be null")
        return self

    def changes(self) -> dict[str, Any]:
        sent = {name: getattr(self, name) for name in self.model_fields_set - {"version"}}
        return {**sent, "phone": self.phone.entry()} if self.phone else sent


class RecipientItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    created_at: datetime
    name: str
    phone: str
    email: str | None
    address: AddressItem | None


class RecipientView(RecipientItem, ReadView):
    pass


class RecipientPage(ReadView):
    items: list[RecipientItem]
    next_cursor: str | None


REBUILT = Replay.rebuilt(
    keep=lambda recipient: {"id": str(recipient.id)},
    load=lambda uow, kept: recipient_queries(uow.session).one(uow.context.actor, UUID(kept["id"])),
)


@router.get("", response_model=RecipientPage, dependencies=[requires(Permission.RECIPIENTS_READ)])
def list_recipients(
    reads: SignedInReads, paging: Paging, search: Annotated[SearchText | None, Query()] = None
) -> Any:
    actor = reads.context.actor
    wanted = (search or "").strip() or None
    return reads.run(
        lambda session: recipient_queries(session).page(actor, wanted, paging), view=RecipientPage
    )


@router.get(
    "/{recipient_id}",
    response_model=RecipientView,
    dependencies=[requires(Permission.RECIPIENTS_READ)],
)
def read_recipient(recipient_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: recipient_queries(session).one(actor, recipient_id), view=RecipientView
    )


@router.post(
    "",
    status_code=201,
    response_model=RecipientView,
    dependencies=[requires(Permission.RECIPIENTS_MANAGE)],
)
@replays(REBUILT)
def save_recipient(sent: NewRecipient, writes: SignedInWrites) -> Any:
    command = SaveRecipient(sent.name, sent.phone.entry(), sent.email, sent.address_id)
    actor = writes.context.actor
    return writes.run(
        lambda uow: recipient_queries(uow.session).one(
            actor, UUID(saved_recipients(uow).save(command).id)
        ),
        permit=lambda uow: saved_recipients(uow).permit(),
        view=RecipientView,
        status_code=201,
    )


@router.patch(
    "/{recipient_id}",
    response_model=RecipientView,
    dependencies=[requires(Permission.RECIPIENTS_MANAGE)],
)
@replays(REBUILT)
def edit_recipient(recipient_id: UUID, sent: RecipientChanges, writes: SignedInWrites) -> Any:
    command = EditRecipient(recipient_id, sent.version, sent.changes())
    actor = writes.context.actor
    return writes.run(
        lambda uow: recipient_queries(uow.session).one(
            actor, UUID(saved_recipients(uow).edit(command).id)
        ),
        permit=lambda uow: saved_recipients(uow).permit(recipient_id),
        view=RecipientView,
        latest=Latest(
            Subject("saved_recipient", recipient_id),
            lambda session: recipient_queries(session).one(actor, recipient_id),
        ),
    )
