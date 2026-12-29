"""The web server that the USSD gateway calls. It runs beside the API, so that a flood of calls
does not take the pages down, and shares its database and commands."""

import hmac
import logging
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import timedelta
from ipaddress import ip_address
from typing import Annotated
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, FastAPI, Path, Request, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy import Engine

from app.consumers import CONSUMERS
from app.features.buyers.wiring import BuyerPartners
from app.features.messages.wiring import Language, MessagePartners
from app.features.phone_menu.wiring import MenuSession
from app.partners import BUYER_PARTNERS, MESSAGE_PARTNERS
from app.shared.clock import Clock, SystemClock
from app.shared.engine import build_engine, build_sessions
from app.shared.errors import AppError, NotFound, TooManyRequests
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import RawBody
from app.shared.http.errors import install_error_handlers
from app.shared.http.middleware import BodyLimit, RequestEnvelope
from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.logs import configure_logging, log_event
from app.shared.network import ClientAddress
from app.shared.rate_limits import build_rate_limiter
from app.shared.reference import reference_for
from app.shared.request_context import Actor, RequestContext
from app.shared.schema_revision import SchemaState, schema_state
from app.shared.settings import UssdSettings
from app.shared.uow import Transactions, UnitOfWork
from ussd_gateway.africas_talking import AfricasTalking
from ussd_gateway.conversation import AnotherPhoneError, Conversation
from ussd_gateway.gateway import Dialled, Gateway, UnreadableCall
from ussd_gateway.turn import Partners
from ussd_gateway.words import say

logger = logging.getLogger(__name__)

LARGEST_CALL = 4 * 1024
MOST_FIELDS = 20
EVERY_CALL = Limit("ussd.calls", 6000, timedelta(minutes=1))
ONE_PHONE = Limit("ussd.phone", 90, timedelta(minutes=10))
STRANGERS = Limit("ussd.strangers", 60, timedelta(minutes=10))


class NoSecretError(Exception):
    """Without one anybody could call in the name of any phone."""


@dataclass(frozen=True)
class Desk:
    settings: UssdSettings
    gateway: Gateway
    transactions: Transactions
    clock: Clock
    limiter: RateLimiter
    messages: MessagePartners = MESSAGE_PARTNERS
    buyers: BuyerPartners = BUYER_PARTNERS
    engine: Engine | None = None


router = APIRouter()


def current_desk(request: Request) -> Desk:
    desk: Desk = request.app.state.desk
    return desk


CurrentDesk = Annotated[Desk, Depends(current_desk)]


def only_the_gateway(
    provider: Annotated[str, Path(max_length=40)],
    secret: Annotated[str, Path(max_length=128)],
    desk: CurrentDesk,
    address: CurrentAddress,
) -> None:
    """A wrong name, a wrong secret and a wrong address get the same answer."""
    known = desk.settings.ussd_secret
    given = secret.encode()
    is_right = known is not None and hmac.compare_digest(given, known.get_secret_value().encode())
    if provider != desk.gateway.name or not is_right or not _comes_from(desk.settings, address):
        count_attempt(desk.limiter, STRANGERS, address.neighbourhood)
        raise NotFound
    count_attempt(desk.limiter, EVERY_CALL, provider)


def _comes_from(settings: UssdSettings, address: ClientAddress) -> bool:
    if not settings.ussd_from:
        return True
    return address.value is not None and any(
        ip_address(address.value) in network for network in settings.ussd_from
    )


@router.post("/ussd/{provider}/{secret}", dependencies=[Depends(only_the_gateway)])
def take_a_step(request: Request, body: RawBody, desk: CurrentDesk) -> PlainTextResponse:
    """Always 200 with a screen: for anything else the gateway shows words of its own."""
    context = RequestContext(
        Actor.provider(desk.gateway.name), request.state.request_id, desk.clock
    )
    text, goes_on = _answer(desk, context, body)
    return PlainTextResponse(desk.gateway.answer(text, goes_on=goes_on))


def _answer(desk: Desk, context: RequestContext, body: bytes) -> tuple[str, bool]:
    try:
        dialled = desk.gateway.read(fields_of(body))
        count_attempt(desk.limiter, ONE_PHONE, dialled.phone.reveal())
        session = _heard(desk, context, dialled)
    except UnreadableCall:
        log_event(logger, logging.WARNING, "ussd.unreadable")
        return say(Language.ENGLISH, "nobody"), False
    except TooManyRequests:
        return say(Language.ENGLISH, "too_many"), False
    except AnotherPhoneError:
        log_event(logger, logging.WARNING, "ussd.another_phone_in_a_call")
        return say(Language.ENGLISH, "over"), False
    except Exception as error:
        log_event(logger, logging.ERROR, "ussd.failed", failure=error)
        reference = reference_for(context.request_id)
        return say(Language.ENGLISH, "broken", reference=reference), False
    return session.answer or "", session.place is not None


def _heard(desk: Desk, context: RequestContext, dialled: Dialled) -> MenuSession:
    def talk(work: Callable[[Conversation], MenuSession]) -> MenuSession:
        with desk.transactions.begin(context) as uow:
            return work(_conversation(uow, desk))

    try:
        return talk(lambda conversation: conversation.hear(dialled))
    except AppError as refused:
        log_event(logger, logging.INFO, "ussd.refused", code=refused.code)
        error = refused
    return talk(lambda conversation: conversation.refuse(dialled, error))


def _conversation(uow: UnitOfWork, desk: Desk) -> Conversation:
    partners = Partners(desk.messages, desk.buyers, desk.limiter)
    return Conversation(uow, desk.gateway.name, partners)


def fields_of(body: bytes) -> Mapping[str, str]:
    """A field that is there twice makes the call unreadable: two readers would choose
    differently which phone it names."""
    if len(body) > LARGEST_CALL:
        raise UnreadableCall
    try:
        pairs = parse_qsl(
            body.decode("ascii"),
            keep_blank_values=True,
            max_num_fields=MOST_FIELDS,
            errors="strict",
        )
    except ValueError:
        raise UnreadableCall from None
    if len({name for name, _ in pairs}) != len(pairs):
        raise UnreadableCall
    return dict(pairs)


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def ready(response: Response, desk: CurrentDesk) -> dict[str, str]:
    if desk.engine is None or schema_state(desk.engine) is SchemaState.READY:
        return {"status": "ok"}
    response.status_code = 503
    return {"status": "not_ready"}


def create_app(desk: Desk | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if desk is not None:
            app.state.desk = desk
            yield
            return
        configure_logging()
        settings, clock = UssdSettings(), SystemClock()
        if settings.ussd_secret is None and not settings.in_development:
            raise NoSecretError("Set USSD_SECRET.")
        engine = build_engine(str(settings.database_url))
        app.state.desk = Desk(
            settings,
            AfricasTalking(),
            Transactions(build_sessions(engine), CONSUMERS),
            clock,
            build_rate_limiter(settings, clock),
            engine=engine,
        )
        yield
        engine.dispose()

    app = FastAPI(
        title="EasyLocker USSD", lifespan=lifespan, openapi_url=None, docs_url=None, redoc_url=None
    )
    app.add_middleware(BodyLimit, max_bytes=LARGEST_CALL)
    app.add_middleware(RequestEnvelope)
    install_error_handlers(app)
    app.include_router(router)
    return app
