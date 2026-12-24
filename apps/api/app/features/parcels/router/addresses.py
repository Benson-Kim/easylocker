from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.features.parcels.commands.recipients import AddAddress
from app.features.parcels.router.fields import AddressText, Area, Landmark
from app.features.parcels.wiring import add_address, recipient_queries
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import RequestModel
from app.shared.http.views import ReadView
from app.shared.http.writes import Replay, SignedInWrites, replays

router = APIRouter(prefix="/addresses", tags=["recipients"])


class PinRequest(RequestModel):
    latitude: Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
    longitude: Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]


class NewAddress(RequestModel):
    text: AddressText
    landmark: Landmark | None = None
    area: Area | None = Field(
        default=None, description="As given for the quote. A parcel to a door needs it."
    )
    pin: PinRequest | None = None


class AddressItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    text: str
    landmark: str | None
    area: str | None
    pin_latitude: float | None
    pin_longitude: float | None


class AddressView(AddressItem, ReadView):
    pass


@router.post(
    "",
    status_code=201,
    response_model=AddressView,
    dependencies=[requires(Permission.RECIPIENTS_MANAGE)],
)
@replays(
    Replay.rebuilt(
        keep=lambda address: {"id": str(address.id)},
        load=lambda uow, kept: recipient_queries(uow.session).address(
            uow.context.actor, UUID(kept["id"])
        ),
    )
)
def enter_address(sent: NewAddress, writes: SignedInWrites) -> Any:
    """An address is never edited: enter a corrected one. Quotes, bookings and saved recipients
    refer to it by id."""
    pin = (sent.pin.latitude, sent.pin.longitude) if sent.pin else None
    command = AddAddress(sent.text, sent.landmark, pin, sent.area)
    actor = writes.context.actor
    return writes.run(
        lambda uow: recipient_queries(uow.session).address(
            actor, UUID(add_address(uow).handle(command).id)
        ),
        permit=lambda uow: add_address(uow).permit(),
        view=AddressView,
        status_code=201,
    )
