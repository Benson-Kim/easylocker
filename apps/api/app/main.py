import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app.features.note.router import router as note_router
from app.shared.clock import Clock, SystemClock
from app.shared.engine import build_engine
from app.shared.http.errors import ErrorBody, install_error_handlers
from app.shared.http.health import router as health_router
from app.shared.http.kernel import Kernel
from app.shared.http.middleware import RequestEnvelope
from app.shared.logs import configure_logging, log_event
from app.shared.settings import Settings, get_settings

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, clock: Clock | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        active = settings or get_settings()
        engine = build_engine(str(active.database_url))
        app.state.kernel = Kernel(
            settings=active,
            engine=engine,
            sessions=sessionmaker(engine, expire_on_commit=False),
            clock=clock or SystemClock(),
        )
        log_event(logger, logging.INFO, "app.started", stub_actor=active.stub_actor_enabled)
        yield
        engine.dispose()

    app = FastAPI(
        title="EasyLocker API",
        lifespan=lifespan,
        responses={422: {"model": ErrorBody}, "default": {"model": ErrorBody}},
    )
    app.add_middleware(RequestEnvelope)
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(note_router)
    return app


app = create_app()
