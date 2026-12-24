from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.shared.http.kernel import Kernel, get_kernel
from app.shared.schema_revision import SchemaState, schema_state

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(response: Response, kernel: Annotated[Kernel, Depends(get_kernel)]) -> dict[str, str]:
    state = schema_state(kernel.engine)
    if state is SchemaState.READY:
        return {"status": "ok"}
    response.status_code = 503
    return {"status": "not_ready", "database": state.value}
