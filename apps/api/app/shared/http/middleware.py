import logging
import re
import time
from collections.abc import Mapping, MutableMapping
from types import MappingProxyType
from typing import Any
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Receive, Scope, Send

from app.shared.errors import TooLarge
from app.shared.http.errors import app_error_response, error_response
from app.shared.logs import log_event, request_id_in_scope

logger = logging.getLogger("app.http")

REQUEST_ID_HEADER = "X-Request-Id"
MAX_BODY_BYTES = 256 * 1024
NOTHING_LARGER: Mapping[str, int] = MappingProxyType({})
_ACCEPTABLE = re.compile(r"[A-Za-z0-9_-]{8,64}")


def client_request_id(headers: Headers) -> str | None:
    """The caller's own id is logged beside ours. It never becomes the reference we quote."""
    supplied = headers.get(REQUEST_ID_HEADER, "")
    return supplied if _ACCEPTABLE.fullmatch(supplied) else None


class RequestEnvelope:
    """Gives every request an id, one log line, safe headers and an answer when it crashes."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        token = request_id_in_scope.set(request_id)
        started = time.perf_counter()
        status: int | None = None

        async def send_with_headers(message: MutableMapping[str, Any]) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers[REQUEST_ID_HEADER] = request_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers.setdefault("Cache-Control", "no-store")
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception as error:
            log_event(logger, logging.ERROR, "request.crashed", failure=error)
            if status is not None:
                raise
            crashed = error_response(500, "internal_error", "Something went wrong on our side.")
            await crashed(scope, receive, send_with_headers)
        finally:
            route = scope.get("route")
            log_event(
                logger,
                logging.INFO,
                "request.finished",
                method=scope["method"],
                route=getattr(route, "path", "unmatched"),
                status_code=status,
                client_request_id=client_request_id(Headers(scope=scope)),
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
            request_id_in_scope.reset(token)


class BodyLimit:
    """Refuses a large body before anything parses it, whoever sent it."""

    def __init__(
        self,
        app: ASGIApp,
        max_bytes: int = MAX_BODY_BYTES,
        larger: Mapping[str, int] = NOTHING_LARGER,
    ) -> None:
        """`larger` names the paths that take a file."""
        self.app = app
        self.max_bytes = max_bytes
        self.larger = larger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        most = self.larger.get(scope.get("path", ""), self.max_bytes)
        declared = Headers(scope=scope).get("content-length", "")
        if declared.isdecimal() and int(declared[:20]) > most:
            await app_error_response(TooLarge())(scope, receive, send)
            return
        received = 0

        async def counted_receive() -> MutableMapping[str, Any]:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > most:
                raise HTTPException(413, TooLarge.message)
            return message

        await self.app(scope, counted_receive, send)
