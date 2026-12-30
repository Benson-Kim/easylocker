from fastapi import APIRouter

from app.features.identity.router import account, members, organisations, sellers, sign_in, staff

router = APIRouter()
for part in (sign_in, account, organisations, members, sellers, staff):
    router.include_router(part.router)

__all__ = ["router"]
