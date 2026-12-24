from app.features.devices.domain import PLATFORM_KINDS, DeviceKind
from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class DevicePolicy:
    """People pair their own devices. Someone else approves, suspends and revokes them."""

    def pair(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.DEVICES_PAIR)

    def pair_kind(self, actor: Actor, kind: DeviceKind) -> Scope:
        scope = self.pair(actor)
        if kind in PLATFORM_KINDS and not scope.everything:
            raise Forbidden("Only operations can pair this kind of device.")
        return scope

    def read(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.DEVICES_READ)

    def manage(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.DEVICES_MANAGE)
