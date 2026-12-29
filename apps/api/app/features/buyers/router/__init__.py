from app.features.buyers.router.parcel import links_router, router
from app.features.buyers.router.report import PHOTO_BODY
from app.features.buyers.router.report import router as report_router

LARGER_BODIES = {"/my-parcel/photos": PHOTO_BODY}
ROUTERS = (router, report_router, links_router)

__all__ = ["LARGER_BODIES", "ROUTERS"]
