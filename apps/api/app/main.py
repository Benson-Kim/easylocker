import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.consumers import CONSUMERS
from app.features.access_grants.router import router as access_grants_router
from app.features.access_grants.wiring import AccessGrantTools, GrantKeys
from app.features.approvals.router import router as approvals_router
from app.features.buyers.router import ROUTERS as BUYER_ROUTERS
from app.features.capacity.router import router as capacity_router
from app.features.claims.router import router as claims_router
from app.features.compliance.router import ROUTERS as COMPLIANCE_ROUTERS
from app.features.counter.router import router as counter_router
from app.features.custody.router import router as custody_router
from app.features.custody.wiring import CustodyPartners
from app.features.devices.router import router as devices_router
from app.features.devices.wiring import build_registry
from app.features.holds.router import router as holds_router
from app.features.identity.queries import staff_hold, staff_names
from app.features.identity.router import router as identity_router
from app.features.identity.wiring import build_identity
from app.features.locations.router import ROUTERS as LOCATION_ROUTERS
from app.features.messages.router import router as messages_router
from app.features.messages.wiring import MessageDesk, desk_from
from app.features.parcels.router import ROUTERS as PARCEL_ROUTERS
from app.features.parcels.wiring import ParcelPartners
from app.features.pay_on_delivery.router import router as pay_on_delivery_router
from app.features.pay_on_delivery.wiring import PayeePartners
from app.features.pricing.router import router as pricing_router
from app.features.settings.router import ROUTERS as SETTING_ROUTERS
from app.features.terms.router import router as terms_router
from app.features.visits.router import router as visits_router
from app.partners import (
    COUNTER_PARTNERS,
    PARCEL_PARTNERS,
    PAYEE_PARTNERS,
    VISIT_PARTNERS,
    buyer_partners,
    counter_peers,
    custody_partners,
    live_checks,
    message_partners,
    supply_partners,
)
from app.partners.claiming_for import CLAIM_PARTNERS
from app.partners.holding import HOLD_PARTNERS
from app.partners.own_parcels import is_own_parcel
from app.partners.papers import PAPER_PARTNERS
from app.shared.clock import Clock, SystemClock
from app.shared.consumers import Consumers
from app.shared.engine import build_engine, build_sessions
from app.shared.http.errors import ErrorBody, install_error_handlers
from app.shared.http.health import router as health_router
from app.shared.http.kernel import Authenticate, Kernel
from app.shared.http.middleware import MAX_BODY_BYTES, BodyLimit, RequestEnvelope
from app.shared.http.writes import refuse_unstorable_views
from app.shared.limits import RateLimiter
from app.shared.logs import configure_logging, log_event
from app.shared.rate_limits import build_rate_limiter
from app.shared.settings import Settings, get_settings
from app.shared.standing import IsOwn, StillHold
from app.shared.uow import Transactions

logger = logging.getLogger(__name__)

FEATURE_ROUTERS: Sequence[APIRouter] = (
    identity_router,
    *SETTING_ROUTERS,
    *LOCATION_ROUTERS,
    capacity_router,
    *COMPLIANCE_ROUTERS,
    pricing_router,
    holds_router,
    claims_router,
    terms_router,
    *PARCEL_ROUTERS,
    pay_on_delivery_router,
    devices_router,
    custody_router,
    access_grants_router,
    approvals_router,
    messages_router,
    *BUYER_ROUTERS,
    visits_router,
    counter_router,
)


def create_app(
    settings: Settings | None = None,
    clock: Clock | None = None,
    *,
    routers: Sequence[APIRouter] = FEATURE_ROUTERS,
    consumers: Consumers = CONSUMERS,
    partners: ParcelPartners | None = None,
    custody: CustodyPartners | None = None,
    payees: PayeePartners = PAYEE_PARTNERS,
    authenticate: Authenticate | None = None,
    still_hold: StillHold = staff_hold,
    is_own: IsOwn = is_own_parcel,
    rate_limiter: RateLimiter | None = None,
    message_desk: MessageDesk | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        active = settings or get_settings()
        engine = build_engine(str(active.database_url))
        time = clock or SystemClock()
        transactions = Transactions(build_sessions(engine), consumers)
        limiter = rate_limiter or build_rate_limiter(active, time)
        identity = build_identity(active, limiter)
        app.state.identity = identity
        registry = build_registry(active)
        app.state.devices = registry
        app.state.supply_partners = supply_partners(registry, active.platform_signing_secret)
        app.state.rate_limiter = limiter
        app.state.look_counter = lambda: app.state.identity.looks(
            transactions, app.state.rate_limiter
        )
        app.state.kernel = Kernel(
            settings=active,
            engine=engine,
            transactions=transactions,
            clock=time,
            hasher=active.request_hasher,
            authenticate=authenticate or identity.authenticator(transactions, time),
            still_hold=still_hold,
            names_of=staff_names,
            is_own=is_own,
        )
        grant_tools = AccessGrantTools(
            GrantKeys(active.grant_code_key_ring), still_hold=still_hold, is_own=is_own
        )
        app.state.access_grant_tools = grant_tools
        app.state.parcel_partners = partners or PARCEL_PARTNERS
        app.state.custody_partners = custody or custody_partners(lambda: grant_tools)
        app.state.message_desk = message_desk or desk_from(active)
        app.state.phone_check_keys = active.login_code_key_ring
        messages = message_partners(
            lambda: grant_tools,
            lambda: identity.codes,
            live_checks(lambda: active.login_code_key_ring),
        )
        app.state.message_partners = messages
        app.state.buyer_partners = buyer_partners(lambda: grant_tools, messages)
        app.state.payee_partners = payees
        app.state.counter_partners = COUNTER_PARTNERS
        app.state.paper_partners = PAPER_PARTNERS
        app.state.hold_partners = HOLD_PARTNERS
        app.state.claim_partners = CLAIM_PARTNERS
        app.state.visit_partners = VISIT_PARTNERS
        app.state.counter_peers = counter_peers(app.state.custody_partners)
        if active.in_development:
            _publish_documentation(app)
        log_event(logger, logging.INFO, "app.started", environment=active.environment)
        yield
        engine.dispose()

    app = FastAPI(
        title="EasyLocker API",
        lifespan=lifespan,
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
        responses={
            413: {"model": ErrorBody, "description": f"The body is over {MAX_BODY_BYTES} bytes."},
            422: {"model": ErrorBody},
            "default": {"model": ErrorBody},
        },
    )
    app.add_middleware(BodyLimit)
    app.add_middleware(RequestEnvelope)
    install_error_handlers(app)
    for router in (health_router, *routers):
        refuse_unstorable_views(router.routes)
        app.include_router(router)
    return app


def _publish_documentation(app: FastAPI) -> None:
    if app.openapi_url is None:
        app.openapi_url = "/openapi.json"
        app.docs_url = "/docs"
        app.setup()


app = create_app()
