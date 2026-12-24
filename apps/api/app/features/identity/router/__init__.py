from fastapi import APIRouter

from app.features.identity.router import account, members, organisations, sign_in

router = APIRouter()
for part in (sign_in, account, organisations, members):
    router.include_router(part.router)

__all__ = ["router"]
