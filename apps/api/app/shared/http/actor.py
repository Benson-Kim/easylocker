from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header

from app.shared.errors import Unauthenticated
from app.shared.http.kernel import Kernel, get_kernel
from app.shared.request_context import Actor


def stub_actor(
    kernel: Annotated[Kernel, Depends(get_kernel)],
    x_stub_user: Annotated[UUID | None, Header()] = None,
    x_stub_organisation: Annotated[UUID | None, Header()] = None,
    x_stub_role: Annotated[str | None, Header(max_length=40)] = None,
) -> Actor:
    """STUB, to be replaced by real sign-in. It believes the caller's headers, so it refuses
    everyone unless STUB_ACTOR_ENABLED is set. Settings allow that only in local and test."""
    if not kernel.settings.stub_actor_enabled or not x_stub_user or not x_stub_organisation:
        raise Unauthenticated
    return Actor.person(x_stub_user, x_stub_organisation, role=x_stub_role)


CurrentPerson = Annotated[Actor, Depends(stub_actor)]
