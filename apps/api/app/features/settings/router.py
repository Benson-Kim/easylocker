from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.features.settings.commands import ChangeSetting, setting_subject
from app.features.settings.domain.scopes import Placement, SettingScope
from app.features.settings.wiring import setting_commands, setting_queries
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/settings", tags=["settings"])

SettingName = Annotated[str, Path(max_length=80, pattern=r"^[a-z_]+\.[a-z_]+$")]
SettingValue = (
    Annotated[bool, Field(strict=True)]
    | Annotated[int, Field(strict=True)]
    | Annotated[str, Field(max_length=400)]
)
StoredValue = Annotated[bool, Field(strict=True)] | int | str


class SettingUpdate(RequestModel):
    """version is the one read for the same scope, 0 when nothing was ever set there. Name the
    organisation or the location to change the value only for it."""

    version: Annotated[int, Field(ge=0, le=2_147_483_646, strict=True)]
    value: SettingValue
    effective_from: AwareDatetime | None = None
    organisation_id: UUID | None = None
    location_id: UUID | None = None

    @model_validator(mode="after")
    def require_one_scope(self) -> "SettingUpdate":
        if self.organisation_id and self.location_id:
            raise ValueError("name an organisation or a location, not both")
        return self

    @property
    def placement(self) -> Placement:
        return Placement(self.organisation_id, self.location_id)


class SettingItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    description: str
    kind: str
    minimum: int | None
    maximum: int | None
    default: StoredValue
    allowed_scopes: list[str]
    in_use: bool = Field(description="False when nothing reads this setting yet.")
    value: StoredValue
    source: str = Field(description="default, platform, organisation or location.")
    version: int


class SettingView(SettingItem, ReadView):
    pass


class SettingList(ReadView):
    items: list[SettingItem]


class SettingChangeItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    revision: int
    value: StoredValue
    effective_from: datetime
    changed_by: UUID
    created_at: datetime
    reason: str | None


class SettingChangePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[SettingChangeItem]
    next_cursor: str | None


def placement(
    organisation_id: Annotated[UUID | None, Query()] = None,
    location_id: Annotated[UUID | None, Query()] = None,
) -> Placement:
    return Placement(organisation_id, location_id)


ForPlacement = Annotated[Placement, Depends(placement)]


def narrowest(wanted: Placement) -> SettingScope:
    return wanted.narrowest_first()[0]


def permit(uow: UnitOfWork) -> None:
    setting_commands(uow).permit()


@router.get("", response_model=SettingList, dependencies=[requires(Permission.SETTINGS_READ)])
def list_settings(reads: SignedInReads, wanted: ForPlacement) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: {"items": setting_queries(session).current(actor, now, wanted)},
        view=SettingList,
    )


@router.get(
    "/{name}", response_model=SettingView, dependencies=[requires(Permission.SETTINGS_READ)]
)
def read_setting(name: SettingName, reads: SignedInReads, wanted: ForPlacement) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: setting_queries(session).one(actor, name, now, wanted), view=SettingView
    )


@router.get(
    "/{name}/history",
    response_model=SettingChangePage,
    dependencies=[requires(Permission.SETTINGS_READ)],
)
def read_setting_history(
    name: SettingName, reads: SignedInReads, wanted: ForPlacement, paging: Paging
) -> Any:
    actor, scope = reads.context.actor, narrowest(wanted)
    return reads.run(
        lambda session: setting_queries(session).history(actor, name, scope, paging),
        view=SettingChangePage,
    )


@router.put(
    "/{name}", response_model=SettingView, dependencies=[requires(Permission.SETTINGS_MANAGE)]
)
def change_setting(name: SettingName, sent: SettingUpdate, writes: SignedInWrites) -> Any:
    actor, now = writes.context.actor, writes.context.now()
    scope = narrowest(sent.placement)
    command = ChangeSetting(name, scope, sent.value, sent.version, sent.effective_from)

    def change(uow: UnitOfWork) -> Any:
        setting_commands(uow).change(command)
        return setting_queries(uow.session).one(actor, name, now, sent.placement)

    return writes.run(
        change,
        permit=permit,
        view=SettingView,
        latest=Latest(
            setting_subject(name, scope),
            lambda session: setting_queries(session).one(actor, name, now, sent.placement),
        ),
    )
